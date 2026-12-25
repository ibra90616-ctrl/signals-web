// Ignis — ventana, contexto GL, entrada y audio de salida. Unico archivo (con su .cpp) que conoce SDL3.
#pragma once
#include "core/core.h"

namespace ig {

// Teclas: mismos codigos que los scancodes USB (los que usa SDL).
namespace key {
enum : int { A = 4, B, C, D, E, F, G, H, I, J, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y, Z,
    N1 = 30, N2, N3, N4, N5, N6, N7, N8, N9, N0, Enter = 40, Esc = 41, Back = 42, Tab = 43, Space = 44, Minus = 45, Equals = 46, LBr = 47, RBr = 48,
    Comma = 54, Period = 55, Slash = 56, F1 = 58, F2, F3, F4, F5, F6, F7, F8, F9, F10, F11, F12, Insert = 73, Home = 74, PgUp = 75, Del = 76, End = 77, PgDn = 78,
    Right = 79, Left = 80, Down = 81, Up = 82, KpMinus = 86, KpPlus = 87, LCtrl = 224, LShift = 225, LAlt = 226, RCtrl = 228, RShift = 229 };
}
// Botones del mando (posicion fisica, estilo Xbox).
namespace pad { enum : int { A = 0, B, X, Y, Back, Guide, Start, LStick, RStick, LB, RB, Up, Down, Left, Right, Count = 26 }; enum : int { LX = 0, LY, RX, RY, LT, RT }; }

struct Input {
    bool down[512]{}, pressed[512]{}, released[512]{};
    bool mdown[8]{}, mpressed[8]{}, mreleased[8]{};   // 1 izq, 2 medio, 3 der
    vec2 mouse, dmouse; float wheel = 0; std::string text; bool dbl = false;
    bool hasPad = false; bool pdown[32]{}, ppressed[32]{}; float axis[6]{};
    bool captured = false;                            // raton capturado (primera persona)
    bool ctrl() const { return down[key::LCtrl] || down[key::RCtrl]; } bool shift() const { return down[key::LShift] || down[key::RShift]; }
    void clearEdges() { memset(pressed, 0, sizeof pressed); memset(released, 0, sizeof released); memset(mpressed, 0, sizeof mpressed); memset(mreleased, 0, sizeof mreleased); memset(ppressed, 0, sizeof ppressed); dmouse = {}; wheel = 0; text.clear(); dbl = false; }
};

struct WindowCfg { std::string title; int w = 1600, h = 900; bool fullscreen = false; int vsync = 1; bool hidden = false; };

class Platform : NoCopy {
public:
    bool init(const WindowCfg& c);
    void shutdown();
    bool pump(Input& in);                 // falso si hay que cerrar
    void swap(); void show();
    void capture(bool on);
    void setFullscreen(bool on); void setVsync(int v); void setSize(int w, int h);
    void startText(bool on);
    void rumble(float lo, float hi, int ms);
    bool focused() const { return focused_; }
    int w = 0, h = 0; float scale = 1;
    std::string exeDir, prefDir, gpu, glver; bool software = false;
    // Audio: el llamado recibe estereo float intercalado a 48 kHz.
    bool openAudio(void (*cb)(float* out, int frames, void* user), void* user);
    void closeAudio();
    static void openUrl(const char* u);
    static void* loadLib(const char* path); static void* libSym(void* lib, const char* name); static void freeLib(void* lib);
private:
    void* win_ = nullptr; void* ctx_ = nullptr; void* pad_ = nullptr; void* audio_ = nullptr; bool focused_ = true;
    void (*acb_)(float*, int, void*) = nullptr; void* auser_ = nullptr; std::vector<float> abuf_;
    static void audioCb(void* self, void* stream, int need, int total);
};

} // namespace ig

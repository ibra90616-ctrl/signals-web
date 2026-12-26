// Ignis — interfaz: dibujo 2D por lotes (formas, texto, iconos, imagenes) y controles de modo inmediato.
// Todo en unidades de una pantalla de 1080 de alto; 'k' las pasa a pixeles. Colores en sRGB.
#pragma once
#include "gfx/device.h"
#include "plat/platform.h"

namespace ig {

extern int gLang;                                                                  // 0 espanol, 1 ingles
inline const char* T(const char* es, const char* en) { return gLang ? en : es; }
inline const std::string& T(const std::string (&n)[2]) { return n[gLang ? (n[1].empty() ? 0 : 1) : 0]; }

struct Rect {
    float x = 0, y = 0, w = 0, h = 0;
    float r() const { return x + w; } float b() const { return y + h; } vec2 c() const { return {x + w / 2, y + h / 2}; } bool in(vec2 p) const { return p.x >= x && p.y >= y && p.x < x + w && p.y < y + h; }
    Rect pad(float a) const { return {x + a, y + a, w - 2 * a, h - 2 * a}; } Rect pad(float a, float c) const { return {x + a, y + c, w - 2 * a, h - 2 * c}; } Rect off(float a, float c) const { return {x + a, y + c, w, h}; }
    Rect top(float a, float g = 0) { Rect q{x, y, w, a}; y += a + g; h -= a + g; return q; } Rect bot(float a, float g = 0) { Rect q{x, y + h - a, w, a}; h -= a + g; return q; }        // cortan una franja y achican el resto
    Rect left(float a, float g = 0) { Rect q{x, y, a, h}; x += a + g; w -= a + g; return q; } Rect right(float a, float g = 0) { Rect q{x + w - a, y, a, h}; w -= a + g; return q; }
    Rect col(int i, int n, float g = 0) const { float a = (w - g * (n - 1)) / n; return {x + i * (a + g), y, a, h}; } Rect mid(float a, float c) const { return {x + (w - a) / 2, y + (h - c) / 2, a, c}; }
};
inline vec4 rgb(u32 c, float a = 1) { return {((c >> 16) & 255) / 255.f, ((c >> 8) & 255) / 255.f, (c & 255) / 255.f, a}; }
inline vec4 fade(vec4 c, float a) { c.w *= a; return c; }
namespace th {                                                                     // paleta
inline const vec4 back = rgb(0x0c0f12), panel = rgb(0x14181d, .93f), box = rgb(0x1e242b), over = rgb(0x2b333c), line = rgb(0x39434e), txt = rgb(0xe9ecef), dim = rgb(0x9fa9b4), faint = rgb(0x66717d), acc = rgb(0xff7a1a), blue = rgb(0x6cc5f0), ok = rgb(0x58c98b), warn = rgb(0xffc043), bad = rgb(0xff5a4d);
}
enum class Fnt : u8 { R, M, S, B, CM, CS, CB, Mono, MonoB, COUNT };
enum class Al : u8 { L, C, R };
enum class Btn : u8 { Normal, Main, Ghost, Danger };

class Ui : NoCopy {
public:
    static Ui& get(); bool init(); void begin(Input& in, int w, int h, float dt, float userScale); void end();
    float W = 1920, H = 1080, k = 1, time = 0, dt = 0; vec2 mouse, dmouse; Input* in = nullptr;
    bool wantMouse = false, wantKeys = false, dry = false, entered = false; std::function<void(int)> sound;       // entered: el ultimo field() se cerro con Enter. wantMouse: el raton esta sobre un panel. dry: hace todo menos dibujar (pruebas al azar). sound: 0 pasar, 1 apretar, 2 volver, 3 error, 4 abrir
    // ---- dibujo ----
    void rect(const Rect& r, vec4 c, float rad = 0); void grad(const Rect& r, vec4 a, vec4 b, bool horiz = false); void border(const Rect& r, vec4 c, float rad = 0, float th = 1); void shadow(const Rect& r, float rad, float blur, vec4 c); void line(vec2 a, vec2 b, vec4 c, float th = 1.5f); void line(const std::vector<vec2>& p, vec4 c, float th = 1.5f, bool close = false); void tri(vec2 a, vec2 b, vec2 c, vec4 col); void arc(vec2 c, float r, float th, float a0, float sweep, vec4 col); void circle(vec2 c, float r, vec4 col) { rect({c.x - r, c.y - r, 2 * r, 2 * r}, col, r); }
    void image(const Rect& r, GLuint tex, vec4 uv = {0, 0, 1, 1}, vec4 c = {1, 1, 1, 1}, float rad = 0); void icon(const Rect& r, const char* name, vec4 c, float th = 0);
    float text(float x, float y, const std::string& s, float size, vec4 c, Fnt f = Fnt::R, Al a = Al::L); float width(const std::string& s, float size, Fnt f = Fnt::R);           // y: borde de arriba del renglon
    void textIn(const Rect& r, const std::string& s, float size, vec4 c, Fnt f = Fnt::R, Al a = Al::L); float wrap(const Rect& r, const std::string& s, float size, vec4 c, Fnt f = Fnt::R, float lead = 1.32f, bool draw = true); // wrap devuelve el alto usado
    void clip(const Rect& r); void unclip(); void ball(const Rect& r, const dmat3& m, const std::vector<std::pair<dvec3, int>>& marks);                                        // bola de actitud; columnas de m: derecha, arriba y nariz de la nave en este-norte-arriba
    void mark(vec2 c, int kind, float s, float alpha = 1);                                                                                                                                  // simbolo de la bola: 0 a favor, 1 en contra, 2 normal, 3 antinormal, 4 afuera, 5 adentro, 6 objetivo, 7 antiobjetivo, 8 maniobra
    void panel(const Rect& r, float rad = 7); void header(const Rect& r, const std::string& s, const char* ico = nullptr); void rule(float x, float y, float w);
    // ---- controles ----
    bool button(const Rect& r, const std::string& s, Btn st = Btn::Normal, const char* ico = nullptr, bool on = false, bool en = true, float size = 0); bool iconBtn(const Rect& r, const char* ico, const std::string& tip, bool on = false, bool en = true); bool toggle(const Rect& r, const std::string& s, bool& v);
    bool slider(const Rect& r, const std::string& s, double& v, double lo, double hi, const std::string& shown, double step = 0, bool log = false); bool combo(const Rect& r, const std::string& s, int& idx, const std::vector<std::string>& it); bool tabs(const Rect& r, int& idx, const std::vector<std::string>& it, const std::vector<const char*>& ico = {}); bool field(const Rect& r, std::string& s, const std::string& hint, int maxLen = 48); bool stepper(const Rect& r, const std::string& s, double& v, double lo, double hi, double step, const std::string& shown); bool swatch(const Rect& r, vec4 c, bool on);
    float scroll(const char* id, const Rect& view, float content); void endScroll(); void tip(const Rect& r, const std::string& s);     // scroll: devuelve cuanto hay que subir el contenido
    bool hover(const Rect& r); bool click(const Rect& r, const char* key = nullptr); void block(const Rect& r) { blocks_.push_back({r, layer_}); }   // block: tapa el raton a lo que esta debajo
    void push(int id) { ids_.push_back(hashId("#", id)); } void pop() { ids_.pop_back(); } void layer(int l) { layer_ = l; } int layer() const { return layer_; }
    float& anim(u32 id) { return anim_[id]; } float ease(u32 id, bool on, float sp = 12); u32 hashId(const char* s, int n = 0) const; bool typing() const { return focus_ != 0; } void unfocus() { focus_ = 0; }
    bool popupOpen() const { return combo_ != 0; }
private:
    struct Vtx { vec2 p, uv; vec4 c, r, k; }; struct Cmd { int layer, seq, first, count; Rect clip; GLuint tex; int prog; dmat3 m; }; struct Glyph { float u0, v0, u1, v1, ox, oy, w, h; bool ok = false; }; struct Font { std::vector<u8> d; std::vector<u8> info; float asc = 0, desc = 0; };
    std::vector<Vtx> v_; std::vector<Cmd> cmds_; std::vector<Rect> clips_; Buffer vb_; GLuint vao_ = 0; Texture atlas_; int ax_ = 1, ay_ = 1, ah_ = 0; std::unordered_map<u64, Glyph> gl_; std::unordered_map<u32, float> adv_, kern_; Font f_[(int)Fnt::COUNT]; std::unordered_map<std::string, std::vector<std::vector<vec2>>> ico_;
    std::vector<u32> ids_; u32 hot_ = 0, active_ = 0, focus_ = 0, combo_ = 0; int caret_ = 0, layer_ = 0; bool selAll_ = false; Rect comboR_; std::unordered_map<u32, float> anim_; struct Blk { Rect r; int l; }; std::vector<Blk> blocks_, prev_; std::string tip_; Rect tipR_; float tipT_ = 0; u32 tipId_ = 0, tipPrev_ = 0; vec2 dragM_; double dragV_ = 0; std::vector<std::pair<u32, Rect>> scr_; bool scrDrag_ = false;
    void quad(const Rect& r, vec4 uv, vec4 c, vec4 a, vec4 b, vec4 k, GLuint tex = 0); void emit(vec2 p, vec2 uv, vec4 c, vec4 r, vec4 k); void cmd(GLuint tex, int prog = 0); const Glyph& glyph(int f, int px, u32 cp, int sub); float advance(int f, u32 cp); int fontFor(int f, u32 cp); float kern(int f, u32 a, u32 b); bool free(const Rect& r) const;
};
std::string num(double v, int dec = 0);                                            // miles separados con espacio fino
std::string dist(double m); std::string speed(double v); std::string massStr(double kg); std::string forceStr(double n); std::string timeStr(double s, bool sign = false);

} // namespace ig

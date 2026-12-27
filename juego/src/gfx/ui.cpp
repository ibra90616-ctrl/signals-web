#include "gfx/ui.h"
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wunused-function"
#pragma GCC diagnostic ignored "-Wsign-compare"
#define STB_TRUETYPE_IMPLEMENTATION
#include "stb/stb_truetype.h"
#pragma GCC diagnostic pop

namespace ig {

int gLang = 0;
Ui& Ui::get() { static Ui u; return u; }
static u32 utf8(const std::string& s, size_t& i) {
    u8 c = (u8)s[i++]; if (c < 0x80) return c; int n = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : 1; u32 v = c & (0x3f >> n); while (n-- && i < s.size()) v = (v << 6) | ((u8)s[i++] & 0x3f); return v;
}
static stbtt_fontinfo* FI(std::vector<u8>& b) { return (stbtt_fontinfo*)b.data(); }
bool Ui::init() {
    static const char* N[] = {"barlow_regular", "barlow_media", "barlow_semi", "barlow_negrita", "barlowc_media", "barlowc_semi", "barlowc_negrita", "b612mono", "b612mono_negrita"}; bool ok = true;
    for (int i = 0; i < (int)Fnt::COUNT; i++) { Font& f = f_[i]; f.info.resize(sizeof(stbtt_fontinfo)); if (!fs::read(fs::data(std::string("fuentes/") + N[i] + ".ttf"), f.d) || !stbtt_InitFont(FI(f.info), f.d.data(), 0)) { LOGE("falta la fuente %s", N[i]); f.d.clear(); ok = false; continue; } int a, d, g; stbtt_GetFontVMetrics(FI(f.info), &a, &d, &g); f.asc = (float)a / (a - d); f.desc = (float)d / (a - d); }
    std::string s; Json j; if (fs::readText(fs::data("iconos.json"), s) && Json::parse(s, j)) for (auto& p : j.items()) { auto& o = ico_[p.first]; for (auto& l : p.second.arr()) { std::vector<vec2> q; for (size_t i = 0; i + 1 < l.size(); i += 2) q.push_back({(float)l[i].num() / 24, (float)l[i + 1].num() / 24}); o.push_back(q); } }
    atlas_.create2D(2048, 2048, GL_R8, 1); atlas_.filter(GL_LINEAR, GL_LINEAR); atlas_.wrap(GL_CLAMP_TO_EDGE); std::vector<u8> z(2048 * 2048, 0); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTextureSubImage2D(atlas_.id, 0, 0, 0, 2048, 2048, GL_RED, GL_UNSIGNED_BYTE, z.data());
    glCreateVertexArrays(1, &vao_); vb_.create(1 << 16, nullptr, GL_STREAM_DRAW); return ok;
}
// Signos que faltan en las fuentes (delta y flechas): dibujados a mano. Coordenadas en alturas de letra, y desde la linea de base.
static bool own(u32 cp) { return cp == 0x394 || cp == 0x2192 || cp == 0x2190 || cp == 0x2265 || cp == 0x2264; }
static bool ownIn(u32 cp, float x, float y, float st) {
    auto seg = [&](float ax, float ay, float bx, float by) { float dx = bx - ax, dy = by - ay, t = clampv(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0.f, 1.f); return hypotf(x - ax - dx * t, y - ay - dy * t) < st; };
    if (cp == 0x394) return seg(.09f, .035f, .33f, .67f) || seg(.33f, .67f, .57f, .035f) || seg(.09f, .035f, .57f, .035f); if (cp == 0x2190) x = .72f - x; if (cp == 0x2192 || cp == 0x2190) return seg(.08f, .33f, .64f, .33f) || seg(.44f, .52f, .64f, .33f) || seg(.44f, .14f, .64f, .33f);
    if (cp == 0x2264) x = .6f - x; return seg(.08f, .60f, .52f, .40f) || seg(.52f, .40f, .08f, .20f) || seg(.08f, .05f, .52f, .05f);
}
int Ui::fontFor(int f, u32 cp) { if (cp < 0x250 || f_[f].d.empty() || stbtt_FindGlyphIndex(FI(f_[f].info), (int)cp)) return f; for (int k : {(int)Fnt::Mono, (int)Fnt::R}) if (!f_[k].d.empty() && stbtt_FindGlyphIndex(FI(f_[k].info), (int)cp)) return k; return f; }   // letra que falta: se toma de otra fuente
static float apreta(int f, u32 cp) { return f < (int)Fnt::Mono || f > (int)Fnt::MonoB ? 0.f : cp == '.' || cp == ',' || cp == ':' ? .25f : cp == ' ' ? .22f : 0.f; }   // en la letra de ancho fijo, puntos y espacios ocupan menos
static bool subi(u32 cp) { return cp >= 0x2080 && cp <= 0x2089; }   // subindices (N2O, CO2): el mismo numero, mas chico y mas abajo
float Ui::advance(int f, u32 cp) { if (cp >= 0x300 && cp < 0x370) return 0; /* acentos sueltos: no se dibujan */ if (subi(cp)) return advance(f, '0' + cp - 0x2080) * .66f; if (own(cp)) return (cp == 0x394 ? .66f : cp >= 0x2260 ? .60f : .72f) * .78f; if (cp >= 0x250) f = fontFor(f, cp); u32 key = (u32)f << 24 | cp; auto it = adv_.find(key); if (it != adv_.end()) return it->second; int a = 0, l = 0; if (!f_[f].d.empty()) stbtt_GetCodepointHMetrics(FI(f_[f].info), (int)cp, &a, &l); float e = f_[f].d.empty() ? .5f : a * stbtt_ScaleForPixelHeight(FI(f_[f].info), 1) - apreta(f, cp); return adv_[key] = e; }
float Ui::kern(int f, u32 a, u32 b) { if (a > 0x24f || b > 0x24f || f >= (int)Fnt::Mono || f_[f].d.empty()) return 0; u32 key = (u32)f << 26 | a << 13 | b; auto it = kern_.find(key); if (it != kern_.end()) return it->second; return kern_[key] = stbtt_GetCodepointKernAdvance(FI(f_[f].info), (int)a, (int)b) * stbtt_ScaleForPixelHeight(FI(f_[f].info), 1); }
const Ui::Glyph& Ui::glyph(int f, int px, u32 cp, int sub) {
    if (cp >= 0x250 && !own(cp)) f = fontFor(f, cp);
    u64 key = (u64)f << 48 | (u64)px << 34 | (u64)sub << 32 | cp; auto it = gl_.find(key); if (it != gl_.end()) return it->second; Glyph g{}; if (f_[f].d.empty()) return gl_[key] = g; if (cp >= 0x300 && cp < 0x370) { g.ok = true; return gl_[key] = g; }
    auto* I = FI(f_[f].info); float s = stbtt_ScaleForPixelHeight(I, (float)px); int gi = stbtt_FindGlyphIndex(I, (int)cp), x0, y0, x1, y1; stbtt_GetGlyphBitmapBoxSubpixel(I, gi, s, s, sub * .25f, 0, &x0, &y0, &x1, &y1); int w = x1 - x0, h = y1 - y0; const float em = px * .78f; if (own(cp)) { x0 = 0; x1 = (int)std::ceil(em * .8f) + 1; y0 = -(int)std::ceil(em * .76f); y1 = 2; w = x1 - x0; h = y1 - y0; } if (w <= 0 || h <= 0) { g.ok = true; return gl_[key] = g; }
    if (ax_ + w + 2 > 2048) { ax_ = 1; ay_ += ah_ + 1; ah_ = 0; } if (ay_ + h + 2 > 2048) { gl_.clear(); ax_ = ay_ = 1; ah_ = 0; std::vector<u8> z(2048 * 2048, 0); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTextureSubImage2D(atlas_.id, 0, 0, 0, 2048, 2048, GL_RED, GL_UNSIGNED_BYTE, z.data()); }   // se lleno: se empieza de nuevo
    std::vector<u8> b((size_t)w * h); if (own(cp)) { float st = maxv(.034f, .5f / em) * (f == (int)Fnt::B || f == (int)Fnt::CB || f == (int)Fnt::MonoB || f == (int)Fnt::CS || f == (int)Fnt::S ? 1.45f : 1.1f); for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { int n = 0; for (int k = 0; k < 16; k++) n += ownIn(cp, (x + (k % 4 + .5f) / 4 - sub * .25f) / em, -(y0 + y + (k / 4 + .5f) / 4) / em, st); b[(size_t)(y * w + x)] = (u8)(n * 255 / 16); } } else stbtt_MakeGlyphBitmapSubpixel(I, b.data(), w, h, w, s, s, sub * .25f, 0, gi); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glTextureSubImage2D(atlas_.id, 0, ax_, ay_, w, h, GL_RED, GL_UNSIGNED_BYTE, b.data());
    g.u0 = ax_ / 2048.f; g.v0 = ay_ / 2048.f; g.u1 = (ax_ + w) / 2048.f; g.v1 = (ay_ + h) / 2048.f; g.ox = (float)x0; g.oy = (float)y0; g.w = (float)w; g.h = (float)h; g.ok = true; ax_ += w + 1; ah_ = maxv(ah_, h); return gl_[key] = g;
}
u32 Ui::hashId(const char* s, int n) const { u32 h = 2166136261u ^ (u32)n * 16777619u; for (u32 i : ids_) h = (h ^ i) * 16777619u; for (; *s; s++) h = (h ^ (u8)*s) * 16777619u; return h ? h : 1; }
float Ui::ease(u32 id, bool on, float sp) { float& a = anim_[id]; float g = on ? 1.f : 0.f; a += (g - a) * minv(1.f, dt * sp); if (std::fabs(g - a) < .004f) a = g; return a; }

void Ui::begin(Input& i, int w, int h, float d, float us) {
    in = &i; dt = d; time += d; k = clampv(h / 1080.f * us, .5f, 5.f); if (w / k < 1280) k = w / 1280.f; W = w / k; H = h / k; mouse = i.captured ? vec2(-1e4f, -1e4f) : i.mouse / k; dmouse = i.dmouse / k; v_.clear(); cmds_.clear(); clips_.clear(); ids_.clear(); layer_ = 0; prev_.swap(blocks_); blocks_.clear(); hot_ = 0; tip_.clear(); tipPrev_ = tipId_; tipId_ = 0;
    wantMouse = false; for (auto& b : prev_) if (b.r.in(mouse)) wantMouse = true; if (active_) wantMouse = true; wantKeys = focus_ != 0; if (!i.mdown[1] && !i.mreleased[1]) { active_ = 0; scrDrag_ = false; }
}
bool Ui::free(const Rect& r) const { if (!r.in(mouse)) return false; if (!clips_.empty() && !clips_.back().in(mouse)) return false; for (auto& b : prev_) if (b.l > layer_ && b.r.in(mouse)) return false; return true; }
bool Ui::hover(const Rect& r) { return free(r) && !active_; }
bool Ui::click(const Rect& r, const char* key) { u32 id = hashId(key ? key : "clic", (int)(r.x * 7 + r.y * 131)); bool o = free(r); if (o && in->mpressed[1]) { active_ = id; } if (active_ == id && in->mreleased[1]) { active_ = 0; if (o) { if (sound) sound(1); return true; } } return false; }

// ---------- Dibujo ----------
void Ui::cmd(GLuint tex, int prog) { Rect c = clips_.empty() ? Rect{0, 0, W, H} : clips_.back(); if (!cmds_.empty()) { Cmd& q = cmds_.back(); if (q.layer == layer_ && (q.tex == tex || !tex || !q.tex) && q.prog == prog && !prog && q.clip.x == c.x && q.clip.y == c.y && q.clip.w == c.w && q.clip.h == c.h) { if (tex) q.tex = tex; return; } } cmds_.push_back({layer_, (int)cmds_.size(), (int)v_.size(), 0, c, tex, prog, {}}); }
void Ui::emit(vec2 p, vec2 uv, vec4 c, vec4 r, vec4 kk) { v_.push_back({p * k, uv, c, r, kk}); cmds_.back().count++; }
void Ui::quad(const Rect& r, vec4 uv, vec4 c, vec4 c2, vec4 a, vec4 kk, GLuint tex) { cmd(tex); vec2 p[4] = {{r.x, r.y}, {r.r(), r.y}, {r.r(), r.b()}, {r.x, r.b()}}, t[4] = {{uv.x, uv.y}, {uv.z, uv.y}, {uv.z, uv.w}, {uv.x, uv.w}}; for (int i : {0, 1, 2, 0, 2, 3}) emit(p[i], t[i], i >= 2 ? c2 : c, a, kk); }
static vec4 cen(const Rect& r, float k) { return {(r.x + r.w / 2) * k, (r.y + r.h / 2) * k, r.w / 2 * k, r.h / 2 * k}; }
void Ui::rect(const Rect& r, vec4 c, float rad) { if (r.w <= 0 || r.h <= 0 || c.w <= 0) return; float m = 1 / k; quad({r.x - m, r.y - m, r.w + 2 * m, r.h + 2 * m}, {}, c, c, cen(r, k), {0, minv(rad, minv(r.w, r.h) / 2) * k, 0, 0}); }
void Ui::grad(const Rect& r, vec4 a, vec4 b, bool hz) { cmd(0); vec2 p[4] = {{r.x, r.y}, {r.r(), r.y}, {r.r(), r.b()}, {r.x, r.b()}}; vec4 c[4] = {a, hz ? b : a, b, hz ? a : b}; for (int i : {0, 1, 2, 0, 2, 3}) emit(p[i], {}, c[i], {}, {3, 0, 0, 0}); }
void Ui::border(const Rect& r, vec4 c, float rad, float w) { float m = 1 / k; quad({r.x - m, r.y - m, r.w + 2 * m, r.h + 2 * m}, {}, c, c, cen(r, k), {4, rad * k, maxv(1.f, w * k), 0}); }
void Ui::shadow(const Rect& r, float rad, float bl, vec4 c) { quad({r.x - bl, r.y - bl, r.w + 2 * bl, r.h + 2 * bl}, {}, c, c, cen(r, k), {5, rad * k, bl * k, 0}); }
void Ui::line(vec2 a, vec2 b, vec4 c, float w) { cmd(0); vec2 d = b - a; float l = length(d); d = l > 1e-6f ? d / l : vec2(1, 0); float e = w / 2 + 1 / k; vec2 n(-d.y * e, d.x * e), t = d * e; vec2 p[4] = {a - t + n, b + t + n, b + t - n, a - t - n}; vec4 A(a.x * k, a.y * k, b.x * k, b.y * k), K(9, maxv(.5f, w * k / 2), 0, 0); if (w * k < 1) c.w *= maxv(.35f, w * k); for (int i : {0, 1, 2, 0, 2, 3}) emit(p[i], {}, c, A, K); }
void Ui::line(const std::vector<vec2>& p, vec4 c, float w, bool cl) { for (size_t i = 0; i + 1 < p.size(); i++) line(p[i], p[i + 1], c, w); if (cl && p.size() > 2) line(p.back(), p[0], c, w); }
void Ui::tri(vec2 a, vec2 b, vec2 c, vec4 col) { cmd(0); for (vec2 p : {a, b, c}) emit(p, {}, col, {}, {3, 0, 0, 0}); }
void Ui::arc(vec2 c, float r, float w, float a0, float sw, vec4 col) { if (sw < 0) { a0 += sw; sw = -sw; } float e = r + w; quad({c.x - e, c.y - e, 2 * e, 2 * e}, {}, col, col, {c.x * k, c.y * k, r * k, w * k}, {6, a0, minv(sw, 6.2831f), 0}); }
void Ui::image(const Rect& r, GLuint tex, vec4 uv, vec4 c, float rad) { quad(r, uv, c, c, cen(r, k), {2, rad * k, 0, 0}, tex); }
void Ui::icon(const Rect& r, const char* n, vec4 c, float w) { auto it = ico_.find(n); if (it == ico_.end()) { border(r.pad(r.w * .2f), c, 2); return; } float s = minv(r.w, r.h); vec2 o(r.x + (r.w - s) / 2, r.y + (r.h - s) / 2); if (w <= 0) w = maxv(1.1f, s * .078f); for (auto& l : it->second) for (size_t i = 0; i + 1 < l.size(); i++) line(o + l[i] * s, o + l[i + 1] * s, c, w); }
float Ui::width(const std::string& s, float size, Fnt f) { float x = 0; u32 pr = 0; for (size_t i = 0; i < s.size();) { u32 c = utf8(s, i); if (pr) x += kern((int)f, pr, c); x += advance((int)f, c); pr = c; } return x * size; }
float Ui::text(float x, float y, const std::string& s, float size, vec4 c, Fnt f, Al a) {
    if (s.empty()) return 0; int px = maxv(6, (int)std::lround(size * k)); float w = width(s, size, f); if (a != Al::L) x -= a == Al::C ? w / 2 : w; float X = x * k, Y = std::round(y * k + f_[(int)f].asc * px), sc = size * k; u32 pr = 0; cmd(atlas_.id); GLuint at = atlas_.id;
    for (size_t i = 0; i < s.size();) { u32 cp = utf8(s, i); if (pr) X += kern((int)f, pr, cp) * sc; const float ax = X - apreta((int)f, cp) * .5f * sc; float fx = std::floor(ax), fr = ax - fx; int sub = px <= 30 ? (int)(fr * 4) : 0; if (px > 30) fx = std::round(ax); const bool sb = subi(cp); const Glyph& g = glyph((int)f, sb ? maxv(6, (int)std::lround(px * .66f)) : px, sb ? '0' + cp - 0x2080 : cp, sub); if (g.w > 0) { cmd(at); float x0 = fx + g.ox, y0 = Y + g.oy + (sb ? std::round(px * .14f) : 0.f); vec2 p[4] = {{x0, y0}, {x0 + g.w, y0}, {x0 + g.w, y0 + g.h}, {x0, y0 + g.h}}, t[4] = {{g.u0, g.v0}, {g.u1, g.v0}, {g.u1, g.v1}, {g.u0, g.v1}}; for (int q : {0, 1, 2, 0, 2, 3}) emit(p[q] / k, t[q], c, {}, {8, 0, 0, 0}); } X += advance((int)f, cp) * sc; pr = cp; }
    return w;
}
void Ui::textIn(const Rect& r, const std::string& s0, float size, vec4 c, Fnt f, Al a) {
    std::string s = s0; float w = width(s, size, f); if (w > r.w + .5f && r.w > 4) { float dots = width("…", size, f); while (!s.empty() && width(s, size, f) + dots > r.w) { do s.pop_back(); while (!s.empty() && ((u8)s.back() & 0xc0) == 0x80); if (!s.empty() && ((u8)s.back() & 0xc0) == 0xc0) s.pop_back(); } s += "…"; }
    float x = a == Al::L ? r.x : a == Al::C ? r.x + r.w / 2 : r.r(); text(x, r.y + (r.h - size) / 2, s, size, c, f, a);
}
float Ui::wrap(const Rect& r, const std::string& s, float size, vec4 c, Fnt f, float lead, bool draw) {
    float y = r.y, sp = advance((int)f, ' ') * size; size_t i = 0; std::string ln; float lw = 0; auto out = [&] { if (draw) text(r.x, y, ln, size, c, f); y += size * lead; ln.clear(); lw = 0; };
    while (i <= s.size()) { size_t e = i; while (e < s.size() && s[e] != ' ' && s[e] != '\n') e++; std::string w = s.substr(i, e - i); float ww = width(w, size, f); if (!ln.empty() && lw + sp + ww > r.w) out(); if (!ln.empty()) { ln += ' '; lw += sp; } ln += w; lw += ww; if (e >= s.size()) break; if (s[e] == '\n') out(); i = e + 1; } if (!ln.empty()) out(); return y - r.y;
}
void Ui::clip(const Rect& r) { Rect c = r; if (!clips_.empty()) { const Rect& p = clips_.back(); float x0 = maxv(c.x, p.x), y0 = maxv(c.y, p.y), x1 = minv(c.r(), p.r()), y1 = minv(c.b(), p.b()); c = {x0, y0, maxv(0.f, x1 - x0), maxv(0.f, y1 - y0)}; } clips_.push_back(c); }
void Ui::unclip() { if (!clips_.empty()) clips_.pop_back(); }
void Ui::ball(const Rect& r, const dmat3& q, const std::vector<std::pair<dvec3, int>>& marks) {
    int l = layer_; cmds_.push_back({l, (int)cmds_.size(), (int)v_.size(), 0, clips_.empty() ? Rect{0, 0, W, H} : clips_.back(), 0, 1, q}); vec4 a = cen(r, k); vec2 p[4] = {{r.x, r.y}, {r.r(), r.y}, {r.r(), r.b()}, {r.x, r.b()}}; for (int i : {0, 1, 2, 0, 2, 3}) emit(p[i], {}, {1, 1, 1, 1}, a, {}); cmds_.push_back({l, (int)cmds_.size(), (int)v_.size(), 0, cmds_.back().clip, 0, 0, {}});
    vec2 c = r.c(); float R = r.w / 2 * .985f; auto pr = [&](const dvec3& w) { dvec3 b = transpose(q) * w; return std::pair<vec2, double>({c.x + (float)b.x * R, c.y - (float)b.y * R}, b.z); };
    static const char* CD[] = {"N", "NE", "E", "SE", "S", "SO", "O", "NO"}; static const char* CE[] = {"N", "NE", "E", "SE", "S", "SW", "W", "NW"}; const char* const* const card = gLang ? CE : CD;
    for (int i = 0; i < 24; i++) { double h = i * 15 * DEG; auto m = pr({std::sin(h), std::cos(h), 0}); if (m.second < .25) continue; float al = (float)smoothstep(.25, .6, m.second); std::string s = i % 3 == 0 ? card[i / 3] : strf("%d", i * 15); text(m.first.x, m.first.y - (i % 3 == 0 ? 17 : 13), s, i % 3 == 0 ? 15.f : 10.5f, fade(i == 0 ? rgb(0xffd0c0) : th::txt, al), Fnt::CS, Al::C); }
    for (int e = -60; e <= 60; e += 30) if (e) for (int i = 0; i < 4; i++) { double h = i * PI / 2 + PI / 4, ce = std::cos(e * DEG); auto m = pr({std::sin(h) * ce, std::cos(h) * ce, std::sin(e * DEG)}); if (m.second < .3) continue; text(m.first.x, m.first.y - 6, strf("%d", std::abs(e)), 11, fade(th::txt, (float)smoothstep(.3, .6, m.second)), Fnt::CS, Al::C); }
    for (auto& mk : marks) { auto m = pr(normalize(mk.first)); if (m.second < .05) continue; mark(m.first, mk.second, 9, (float)smoothstep(.05, .3, m.second)); }
    vec4 w = th::acc; line({c.x - 34, c.y}, {c.x - 13, c.y}, w, 3); line({c.x + 13, c.y}, {c.x + 34, c.y}, w, 3); line({c.x - 13, c.y}, {c.x, c.y + 9}, w, 3); line({c.x + 13, c.y}, {c.x, c.y + 9}, w, 3); circle(c, 2.4f, w);
}
void Ui::mark(vec2 o, int k_, float s, float al) {   // simbolos de la bola de actitud
        static const vec4 MC[] = {rgb(0xd7ff3e), rgb(0xd7ff3e), rgb(0xd68bff), rgb(0xd68bff), rgb(0x57d5ff), rgb(0x57d5ff), rgb(0xff6fb1), rgb(0xff6fb1), rgb(0x4f9dff)}; vec4 col = fade(MC[clampv(k_, 0, 8)], al);
        switch (k_) {   // 0 a favor, 1 en contra, 2 normal, 3 antinormal, 4 afuera, 5 adentro, 6 objetivo, 7 antiobjetivo, 8 maniobra
            case 0: arc(o, s * .62f, 2, 0, 6.2831f, col); line({o.x - s * 1.3f, o.y}, {o.x - s * .62f, o.y}, col, 2); line({o.x + s * .62f, o.y}, {o.x + s * 1.3f, o.y}, col, 2); line({o.x, o.y - s * 1.3f}, {o.x, o.y - s * .62f}, col, 2); circle(o, 1.6f, col); break;
            case 1: arc(o, s * .62f, 2, 0, 6.2831f, col); line({o.x - s * .45f, o.y - s * .45f}, {o.x + s * .45f, o.y + s * .45f}, col, 2); line({o.x - s * .45f, o.y + s * .45f}, {o.x + s * .45f, o.y - s * .45f}, col, 2); line({o.x, o.y - s * 1.25f}, {o.x, o.y - s * .62f}, col, 2); line({o.x - s * 1.1f, o.y + s * .62f}, {o.x - s * .52f, o.y + s * .34f}, col, 2); line({o.x + s * 1.1f, o.y + s * .62f}, {o.x + s * .52f, o.y + s * .34f}, col, 2); break;
            case 2: case 3: { float d = k_ == 2 ? 1.f : -1.f; line({{o.x, o.y - s * d}, {o.x + s, o.y + s * .7f * d}, {o.x - s, o.y + s * .7f * d}}, col, 2, true); circle(o, 1.6f, col); break; }
            case 4: case 5: arc(o, s * .7f, 2, 0, 6.2831f, col); for (int i = 0; i < 4; i++) { float a = i * PIf / 2 + PIf / 4, u = k_ == 4 ? 1.35f : .25f; line({o.x + std::cos(a) * s * .7f, o.y + std::sin(a) * s * .7f}, {o.x + std::cos(a) * s * u, o.y + std::sin(a) * s * u}, col, 2); } break;
            case 6: case 7: for (int i = 0; i < 4; i++) { float a = i * PIf / 2 + (k_ == 6 ? 0 : PIf / 4); line({o.x + std::cos(a) * s * .4f, o.y + std::sin(a) * s * .4f}, {o.x + std::cos(a) * s * 1.1f, o.y + std::sin(a) * s * 1.1f}, col, 2.4f); } arc(o, s * 1.1f, 1.6f, 0, 6.2831f, col); break;
            default: line({{o.x, o.y - s * 1.1f}, {o.x + s * .9f, o.y}, {o.x, o.y + s * 1.1f}, {o.x - s * .9f, o.y}}, col, 2.2f, true); circle(o, 2, col); }
}
void Ui::panel(const Rect& r, float rad) { shadow({r.x + 2, r.y + 5, r.w - 4, r.h - 4}, rad, 16, rgb(0x000000, .38f)); rect(r, th::panel, rad); border(r, rgb(0xffffff, .075f), rad); block(r); }
void Ui::header(const Rect& r, const std::string& s, const char* ico) { float x = r.x; if (ico) { icon({x, r.y + (r.h - 18) / 2, 18, 18}, ico, th::acc); x += 26; } textIn({x, r.y, r.r() - x, r.h}, s, 19, th::txt, Fnt::CS); }
void Ui::rule(float x, float y, float w) { rect({x, y, w, 1}, rgb(0xffffff, .08f)); }

// ---------- Controles ----------
bool Ui::button(const Rect& r, const std::string& s, Btn st, const char* ico, bool on, bool en, float size) {
    u32 id = hashId(s.c_str(), (int)r.x * 31 + (int)r.y); bool o = en && free(r) && (!active_ || active_ == id); if (o && hot_ != id) hot_ = id; bool was = anim_[id] > .01f; float a = ease(id, o); if (o && !was && sound) sound(0); bool dn = active_ == id && o; if (o && in->mpressed[1]) active_ = id; bool hit = false; if (active_ == id && in->mreleased[1]) { active_ = 0; if (o) { hit = true; if (sound) sound(1); } }
    vec4 bg = th::box, bh = th::over, tx = th::txt, bd = rgb(0xffffff, .09f); if (st == Btn::Main) { bg = rgb(0xf06a10); bh = rgb(0xff8d3a); tx = rgb(0x1a0d04); bd = rgb(0xffffff, .22f); } else if (st == Btn::Ghost) { bg = rgb(0xffffff, 0); bh = rgb(0xffffff, .09f); bd = rgb(0xffffff, 0); } else if (st == Btn::Danger) { bg = rgb(0x4a1b18); bh = rgb(0x7c2a24); tx = rgb(0xffd9d4); }
    if (on) { bg = rgb(0x45280f); bh = rgb(0x5c3512); bd = th::acc; if (st != Btn::Main) tx = rgb(0xffd2ae); } vec4 c = lerp(bg, bh, a); Rect q = dn ? r.off(0, 1) : r; if (!en) { c = fade(c, .55f); tx = fade(tx, .38f); } rect(q, c, 5); if (bd.w > 0) border(q, bd, 5);
    if (size <= 0) size = clampv(r.h * .47f, 13.f, 20.f); float iw = ico ? size * 1.15f : 0, tw = s.empty() ? 0 : width(s, size, Fnt::S), tot = iw + (ico && !s.empty() ? 8 : 0) + tw, x = st == Btn::Ghost && r.w > 200 ? r.x + 16 : r.x + maxv(8.f, (r.w - tot) / 2); if (ico) { icon({x, q.y + (q.h - iw) / 2, iw, iw}, ico, tx); x += iw + 8; } if (!s.empty()) textIn({x, q.y, q.r() - x - 6, q.h}, s, size, tx, Fnt::S); return hit;
}
bool Ui::iconBtn(const Rect& r, const char* ico, const std::string& t, bool on, bool en) {
    u32 id = hashId(ico, (int)r.x * 31 + (int)r.y); bool o = en && free(r) && (!active_ || active_ == id); bool was = anim_[id] > .01f; float a = ease(id, o); if (o && !was && sound) sound(0); if (o && in->mpressed[1]) active_ = id; bool hit = false; if (active_ == id && in->mreleased[1]) { active_ = 0; if (o) { hit = true; if (sound) sound(1); } }
    vec4 c = on ? rgb(0x45280f, 1) : lerp(rgb(0x1e242b, .75f), th::over, a), tx = on ? rgb(0xffb27a) : lerp(th::dim, th::txt, a); rect(r, c, 5); border(r, on ? fade(th::acc, .8f) : rgb(0xffffff, .07f), 5); float s = minv(r.w, r.h) * .56f; icon(r.mid(s, s), ico, en ? tx : fade(tx, .3f)); if (!t.empty()) tip(r, t); return hit;
}
bool Ui::toggle(const Rect& r, const std::string& s, bool& v) {
    u32 id = hashId(s.c_str(), (int)r.x * 31 + (int)r.y + 7); bool o = free(r) && (!active_ || active_ == id); float a = ease(id, v, 14); if (o && in->mpressed[1]) active_ = id; bool hit = false; if (active_ == id && in->mreleased[1]) { active_ = 0; if (o) { v = !v; hit = true; if (sound) sound(1); } }
    Rect b{r.r() - 38, r.y + (r.h - 20) / 2, 38, 20}; rect(b, lerp(rgb(0x323b45), rgb(0xf06a10), a), 10); circle({b.x + 10 + 18 * a, b.y + 10}, 7.4f, rgb(0xf4f6f8)); textIn({r.x, r.y, r.w - 46, r.h}, s, 15, o ? th::txt : lerp(th::dim, th::txt, .5f), Fnt::M); return hit;
}
bool Ui::slider(const Rect& r, const std::string& s, double& v, double lo, double hi, const std::string& shown, double step, bool lg) {
    u32 id = hashId(s.c_str(), (int)r.x * 31 + (int)r.y + 13); float ly = r.y + r.h - 9; Rect tr{r.x, ly - 2, r.w, 4}; Rect hr{r.x - 4, r.y, r.w + 8, r.h}; bool o = free(hr) && (!active_ || active_ == id); if (o && in->mpressed[1]) { active_ = id; } bool ch = false; double u = lg ? std::log(maxv(v, 1e-12) / lo) / std::log(hi / lo) : (v - lo) / maxv(1e-12, hi - lo);
    auto put = [&](double q) { double n = lg ? lo * std::pow(hi / lo, clampv(q, 0., 1.)) : lo + (hi - lo) * clampv(q, 0., 1.); if (step > 0) n = clampv(std::round(n / step) * step, lo, hi); if (n != v) { v = n; ch = true; } u = lg ? std::log(maxv(v, 1e-12) / lo) / std::log(hi / lo) : (v - lo) / maxv(1e-12, hi - lo); };
    if (active_ == id && (in->mdown[1] || in->mreleased[1])) put((mouse.x - r.x) / r.w); else if (o && in->wheel != 0) { put(u + in->wheel * (step > 0 && !lg ? step / maxv(1e-12, hi - lo) : .01)); in->wheel = 0; } u = clampv(u, 0., 1.);
    float a = ease(id, o || active_ == id); textIn({r.x, r.y, r.w * .62f, r.h - 16}, s, 14, lerp(th::dim, th::txt, a), Fnt::M); textIn({r.x + r.w * .5f, r.y, r.w * .5f, r.h - 16}, shown, 13.5f, th::txt, Fnt::MonoB, Al::R); rect(tr, rgb(0x323b45), 2); rect({tr.x, tr.y, (float)(tr.w * u), 4}, th::acc, 2); circle({(float)(tr.x + tr.w * u), ly}, 6.f + 1.5f * a, rgb(0xf4f6f8)); return ch;
}
bool Ui::stepper(const Rect& r, const std::string& s, double& v, double lo, double hi, double st, const std::string& shown) { push((int)hashId(s.c_str())); bool ch = false; textIn({r.x, r.y, r.w - 150, r.h}, s, 14, th::dim, Fnt::M); Rect b{r.r() - 142, r.y, 142, r.h}; if (iconBtn({b.x, b.y, r.h, r.h}, "minus", "", false, v > lo + 1e-9)) { v = maxv(lo, v - st); ch = true; } textIn({b.x + r.h, b.y, b.w - 2 * r.h, b.h}, shown, 14, th::txt, Fnt::MonoB, Al::C); if (iconBtn({b.r() - r.h, b.y, r.h, r.h}, "plus", "", false, v < hi - 1e-9)) { v = minv(hi, v + st); ch = true; } pop(); return ch; }
bool Ui::swatch(const Rect& r, vec4 c, bool on) { bool h = hover(r); rect(r, c, 4); border(r, on ? th::acc : rgb(0xffffff, h ? .6f : .18f), 4, on ? 2.5f : 1); return click(r, "muestra"); }
bool Ui::combo(const Rect& r, const std::string& s, int& idx, const std::vector<std::string>& it) {
    u32 id = hashId(s.c_str(), (int)r.x * 31 + (int)r.y + 17); Rect b = r; if (!s.empty()) { float lw = r.w * .42f; textIn({r.x, r.y, lw - 8, r.h}, s, 14, th::dim, Fnt::M); b = {r.x + lw, r.y, r.w - lw, r.h}; } bool o = free(b) && !active_; float a = ease(id, o || combo_ == id); rect(b, lerp(th::box, th::over, a), 5); border(b, combo_ == id ? th::acc : rgb(0xffffff, .09f), 5); textIn({b.x + 10, b.y, b.w - 34, b.h}, idx >= 0 && idx < (int)it.size() ? it[(size_t)idx] : "—", 14.5f, th::txt, Fnt::M); icon({b.r() - 24, b.y + (b.h - 14) / 2, 14, 14}, "chevron-down", th::dim);
    bool open = combo_ == id, ch = false; if (o && in->mpressed[1]) { combo_ = open ? 0 : id; if (sound) sound(1); in->mpressed[1] = false; return false; } if (!open) return false;
    int ol = layer_; layer_ = 90; auto cs = clips_; clips_.clear(); float rh = 30, h = minv((float)it.size() * rh + 8, 380.f); Rect p{b.x, b.b() + 4, b.w, h}; if (p.b() > H - 6) p.y = b.y - h - 4; panel(p, 6); rect(p, rgb(0x1a2027), 6); border(p, th::line, 6); Rect v = p.pad(4); push((int)id); float off = scroll("lista", v, (float)it.size() * rh);
    for (size_t i = 0; i < it.size(); i++) { Rect q{v.x, v.y + i * rh - off, v.w, rh}; if (q.b() < v.y || q.y > v.b()) continue; bool h2 = free(q); if (h2 || (int)i == idx) rect(q, h2 ? th::over : rgb(0x45280f), 4); textIn(q.pad(8, 0), it[i], 14.5f, th::txt, Fnt::M); if (h2 && in->mpressed[1]) { idx = (int)i; ch = true; combo_ = 0; if (sound) sound(1); in->mpressed[1] = false; } } endScroll(); pop();
    if (in->mpressed[1] && !p.in(mouse)) combo_ = 0; if (in->pressed[key::Esc]) { combo_ = 0; in->pressed[key::Esc] = false; } clips_ = cs; layer_ = ol; return ch;
}
bool Ui::tabs(const Rect& r, int& idx, const std::vector<std::string>& it, const std::vector<const char*>& ico) {
    bool ch = false; int n = (int)it.size(); rect(r, rgb(0x0f1317, .8f), 6); for (int i = 0; i < n; i++) { Rect q = r.pad(3).col(i, n, 3); u32 id = hashId("pest", i + (int)r.x * 31 + (int)r.y); bool o = free(q); float a = ease(id, o || i == idx); if (i == idx) rect(q, rgb(0x2d3641), 4); else if (a > .01f) rect(q, fade(th::over, a * .5f), 4); vec4 c = i == idx ? th::txt : lerp(th::faint, th::dim, a); float s = clampv(r.h * .42f, 13.f, 16.f); if (i < (int)ico.size() && ico[(size_t)i]) { float tw = it[(size_t)i].empty() ? 0 : width(it[(size_t)i], s, Fnt::S) + 7; float x = q.x + (q.w - tw - s * 1.15f) / 2; icon({x, q.y + (q.h - s * 1.15f) / 2, s * 1.15f, s * 1.15f}, ico[(size_t)i], i == idx ? th::acc : c); textIn({x + s * 1.15f + 7, q.y, q.r() - x, q.h}, it[(size_t)i], s, c, Fnt::S); } else textIn(q, it[(size_t)i], s, c, Fnt::S, Al::C); if (i == idx) rect({q.x + q.w * .3f, q.b() - 2, q.w * .4f, 2}, th::acc, 1); push(i); if (click(q, "pest") && i != idx) { idx = i; ch = true; } pop(); } return ch;
}
bool Ui::field(const Rect& r, std::string& s, const std::string& hint, int mx) {
    u32 id = hashId(hint.c_str(), (int)r.x * 31 + (int)r.y + 23); bool o = free(r), f = focus_ == id, ch = false; entered = false; if (in->mpressed[1]) { if (o) { focus_ = id; caret_ = (int)s.size(); selAll_ = !f; f = true; } else if (f) { focus_ = 0; f = false; } }
    rect(r, f ? rgb(0x0f1317) : th::box, 5); border(r, f ? th::acc : rgb(0xffffff, o ? .2f : .09f), 5); float sz = clampv(r.h * .46f, 13.f, 19.f); Rect q = r.pad(10, 0);
    if (f) {
        wantKeys = true; caret_ = clampv(caret_, 0, (int)s.size()); auto prev = [&](int c) { do c--; while (c > 0 && ((u8)s[(size_t)c] & 0xc0) == 0x80); return maxv(0, c); }; auto next = [&](int c) { do c++; while (c < (int)s.size() && ((u8)s[(size_t)c] & 0xc0) == 0x80); return minv((int)s.size(), c); };
        if (!in->text.empty()) { if (selAll_) { s.clear(); caret_ = 0; } if ((int)s.size() + (int)in->text.size() <= mx) { s.insert((size_t)caret_, in->text); caret_ += (int)in->text.size(); ch = true; } selAll_ = false; in->text.clear(); }
        if (in->pressed[key::Back]) { if (selAll_) { s.clear(); caret_ = 0; ch = true; } else if (caret_ > 0) { int p = prev(caret_); s.erase((size_t)p, (size_t)(caret_ - p)); caret_ = p; ch = true; } selAll_ = false; } if (in->pressed[key::Del]) { if (selAll_) { s.clear(); caret_ = 0; } else if (caret_ < (int)s.size()) s.erase((size_t)caret_, (size_t)(next(caret_) - caret_)); ch = true; selAll_ = false; }
        if (in->pressed[key::Left]) { caret_ = prev(caret_); selAll_ = false; } if (in->pressed[key::Right]) { caret_ = next(caret_); selAll_ = false; } if (in->pressed[key::Home]) caret_ = 0; if (in->pressed[key::End]) caret_ = (int)s.size(); if (in->ctrl() && in->pressed[key::A]) selAll_ = true; if (in->pressed[key::Enter] || in->pressed[key::Esc]) { entered = in->pressed[key::Enter]; focus_ = 0; in->pressed[key::Enter] = in->pressed[key::Esc] = false; f = false; }
        float cw = width(s.substr(0, (size_t)caret_), sz, Fnt::M); if (selAll_ && !s.empty()) rect({q.x - 2, q.y + 6, width(s, sz, Fnt::M) + 4, q.h - 12}, rgb(0xff7a1a, .35f), 3); else if (std::fmod(time, 1.f) < .55f) rect({q.x + cw, q.y + 7, 1.6f, q.h - 14}, th::acc);
    }
    if (s.empty() && !f) textIn(q, hint, sz, th::faint, Fnt::M); else textIn(q, s, sz, th::txt, Fnt::M); return ch;
}
float Ui::scroll(const char* nm, const Rect& v, float ch) {
    u32 id = hashId(nm, 1001); float& off = anim_[id]; float mx = maxv(0.f, ch - v.h); if (free(v) && in->wheel != 0 && !active_) { off -= in->wheel * 64; in->wheel = 0; }
    if (mx > 0) { Rect tr{v.r() - 6, v.y, 6, v.h}; float bh = maxv(28.f, v.h * v.h / ch), by = v.y + (v.h - bh) * clampv(off / mx, 0.f, 1.f); Rect hb{tr.x - 4, by, 12, bh}; if (free({tr.x - 4, tr.y, 12, tr.h}) && in->mpressed[1]) { active_ = id; dragM_ = mouse; dragV_ = off; if (!hb.in(mouse)) dragV_ = off = (mouse.y - v.y - bh / 2) / (v.h - bh) * mx; } if (active_ == id) off = (float)dragV_ + (mouse.y - dragM_.y) / maxv(1.f, v.h - bh) * mx; off = clampv(off, 0.f, mx); by = v.y + (v.h - bh) * off / mx; rect({tr.x + 1, by, 4, bh}, active_ == id ? th::acc : rgb(0xffffff, .2f), 2); } else off = 0;
    clip(v); return off;
}
void Ui::endScroll() { unclip(); }
void Ui::tip(const Rect& r, const std::string& s) { if (s.empty() || !free(r) || active_) return; tipId_ = hashId(s.c_str(), (int)r.x); tip_ = s; tipR_ = r; }

void Ui::end() {
    tipT_ = tipId_ && tipId_ == tipPrev_ ? tipT_ + dt : 0; if (tipId_ && tipT_ > .35f) { layer_ = 99; clips_.clear(); float mw = minv(340.f, W * .3f), w = 0; { std::string l; for (size_t i = 0; i <= tip_.size(); i++) { if (i == tip_.size() || tip_[i] == '\n') { w = maxv(w, width(l, 14, Fnt::M)); l.clear(); } else l += tip_[i]; } } w = minv(w, mw) + .5f; float h = wrap({0, 0, w, 0}, tip_, 14, th::txt, Fnt::M, 1.32f, false); Rect b{tipR_.x + tipR_.w / 2 - w / 2 - 10, tipR_.b() + 8, w + 20, h + 12}; if (b.b() > H - 4) b.y = tipR_.y - b.h - 8; b.x = clampv(b.x, 6.f, W - b.w - 6); shadow(b, 5, 10, rgb(0, .5f)); rect(b, rgb(0x262e37), 5); border(b, th::line, 5); wrap({b.x + 10, b.y + 7, w, h}, tip_, 14, th::txt, Fnt::M); }
    if (v_.empty() || dry) return; std::stable_sort(cmds_.begin(), cmds_.end(), [](const Cmd& a, const Cmd& b) { return a.layer < b.layer; }); vb_.stream(v_.data(), v_.size() * sizeof(Vtx)); glVertexArrayVertexBuffer(vao_, 0, vb_.id, 0, sizeof(Vtx)); static const struct { int n; size_t o; } A[] = {{2, 0}, {2, 8}, {4, 16}, {4, 32}, {4, 48}}; for (GLuint i = 0; i < 5; i++) { glEnableVertexArrayAttrib(vao_, i); glVertexArrayAttribFormat(vao_, i, A[i].n, GL_FLOAT, GL_FALSE, (GLuint)A[i].o); glVertexArrayAttribBinding(vao_, i, 0); }
    int pw = (int)std::lround(W * k), ph = (int)std::lround(H * k); glBindFramebuffer(GL_FRAMEBUFFER, 0); glViewport(0, 0, pw, ph); glDisable(GL_DEPTH_TEST); glDisable(GL_CULL_FACE); glEnable(GL_BLEND); glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA); glEnable(GL_SCISSOR_TEST); glBindVertexArray(vao_); vec4 sc(2.f / pw, -2.f / ph, -1, 1);
    Shader& a = ShaderLib::get().gfx("ui.vs.glsl", "ui.fs.glsl"); Shader& b = ShaderLib::get().gfx("ui.vs.glsl", "bola.fs.glsl"); a.set("uPant", sc); b.set("uPant", sc); atlas_.bind(0); int cur = -1;
    for (auto& c : cmds_) { if (!c.count) continue; if (cur != c.prog) { (c.prog ? b : a).use(); cur = c.prog; } if (c.prog) b.set("uM", mat3(c.m)); int x0 = (int)std::floor(c.clip.x * k), y0 = (int)std::floor(c.clip.y * k), x1 = (int)std::ceil(c.clip.r() * k), y1 = (int)std::ceil(c.clip.b() * k); glScissor(x0, ph - y1, maxv(0, x1 - x0), maxv(0, y1 - y0)); if (c.tex && c.tex != atlas_.id) glBindTextureUnit(1, c.tex); glDrawArrays(GL_TRIANGLES, c.first, c.count); }
    glDisable(GL_SCISSOR_TEST); glDisable(GL_BLEND);
}

// ---------- Numeros ----------
std::string num(double v, int d) { if (!std::isfinite(v)) return "—"; std::string s = strf("%.*f", d, std::fabs(v)); size_t p = s.find('.'); if (p == std::string::npos) p = s.size(); for (int i = (int)p - 3; i > 0; i -= 3) s.insert((size_t)i, " "); if (v < 0 && s.find_first_not_of("0. ") != std::string::npos) s = "-" + s; return s; }
std::string dist(double m) { double a = std::fabs(m); if (!std::isfinite(m)) return "—"; if (a < 1000) return num(m, a < 10 ? 2 : a < 100 ? 1 : 0) + " m"; if (a < 1e6) return num(m / 1e3, a < 1e4 ? 2 : a < 1e5 ? 1 : 0) + " km"; if (a < 1e9) return num(m / 1e3, 0) + " km"; if (a < 2e10) return num(m / 1e9, 2) + T(" M km", " M km"); return num(m / 1.495978707e11, 3) + T(" UA", " AU"); }
std::string speed(double v) { double a = std::fabs(v); return a < 10000 ? num(v, a < 100 ? 1 : 0) + " m/s" : num(v / 1000, 2) + " km/s"; }
std::string massStr(double kg) { double a = std::fabs(kg); return a < 1 ? num(kg * 1000, a < .1 ? 1 : 0) + " g" : a < 1000 ? num(kg, a < 10 ? 2 : a < 100 ? 1 : 0) + " kg" : num(kg / 1000, a < 1e4 ? 2 : a < 1e5 ? 1 : 0) + " t"; }
std::string forceStr(double n) { double a = std::fabs(n); return a < 1000 ? num(n, a < 10 ? 2 : a < 100 ? 1 : 0) + " N" : a < 1e6 ? num(n / 1e3, a < 1e5 ? 1 : 0) + " kN" : num(n / 1e6, 2) + " MN"; }
std::string timeStr(double s, bool sg) { if (!std::isfinite(s)) return "—"; std::string p = s < 0 ? (sg ? "T-" : "-") : (sg ? "T+" : ""); s = std::fabs(s); i64 t = (i64)std::floor(s + 1e-6), d = t / 86400; int h = (int)(t / 3600 % 24), m = (int)(t / 60 % 60), q = (int)(t % 60); if (d > 730) return p + strf("%.1f %s", (double)t / 31557600., T("años", "years")); return d ? p + strf("%lldd %02d:%02d:%02d", (long long)d, h, m, q) : p + (h || sg ? strf("%02d:%02d:%02d", h, m, q) : strf("%02d:%02d", m, q)); }

} // namespace ig

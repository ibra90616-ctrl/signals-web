#include "gfx/device.h"
#include <set>
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#include "stb/stb_image.h"
#include "stb/stb_image_write.h"
#include "stb/stb_dxt.h"

namespace ig {

int masCerca(const std::vector<dvec4>& q, const dvec3& cam, vec4* o, int max) { if (q.empty()) return 0; static thread_local std::vector<std::pair<double, size_t>> l; l.clear(); for (size_t i = 0; i < q.size(); i++) l.push_back({length2(q[i].xyz() - cam), i}); const size_t n = minv<size_t>(q.size(), (size_t)max); std::partial_sort(l.begin(), l.begin() + (long)n, l.end()); for (size_t i = 0; i < n; i++) { const dvec4& a = q[l[i].second]; o[i] = vec4(vec3(a.xyz() - cam), (float)a.w); } return (int)n; }

GLuint gEmptyVao = 0;
static float gMaxAniso = 1; bool gSoftGL = false;

static void APIENTRY dbg(GLenum src, GLenum type, GLuint id, GLenum sev, GLsizei, const GLchar* msg, const void*) {
    (void)src; (void)id; if (sev == GL_DEBUG_SEVERITY_NOTIFICATION) return;
    if (type == GL_DEBUG_TYPE_PERFORMANCE && sev != GL_DEBUG_SEVERITY_HIGH) return;
    // el controlador de video puede llamar desde hilos propios y hasta despues del cierre: con candado y sin destruir nunca la lista
    static std::mutex& mx = *new std::mutex; static auto& seen = *new std::map<std::string, int>; { std::lock_guard<std::mutex> g(mx); if (seen.size() > 200 || ++seen[msg] > 3) return; }
    logf(type == GL_DEBUG_TYPE_ERROR ? LogLevel::Error : LogLevel::Warn, "GL: %s", msg);
}
void initDevice() {
    glCreateVertexArrays(1, &gEmptyVao);
    { const char* r = (const char*)glGetString(GL_RENDERER); std::string s = r ? r : ""; gSoftGL = s.find("llvmpipe") != std::string::npos || s.find("softpipe") != std::string::npos || s.find("SwiftShader") != std::string::npos; }
    glGetFloatv(GL_MAX_TEXTURE_MAX_ANISOTROPY, &gMaxAniso); if (gMaxAniso < 1) gMaxAniso = 1;
    glEnable(GL_TEXTURE_CUBE_MAP_SEAMLESS); glPixelStorei(GL_UNPACK_ALIGNMENT, 1); glPixelStorei(GL_PACK_ALIGNMENT, 1);
    glClipControl(GL_LOWER_LEFT, GL_ZERO_TO_ONE);
    if (glDebugMessageCallback) { glEnable(GL_DEBUG_OUTPUT); if (getenv("IGNIS_GLDEBUG")) glEnable(GL_DEBUG_OUTPUT_SYNCHRONOUS); glDebugMessageCallback(dbg, nullptr); }
}

// ---------- Texturas ----------
void Texture::create2D(int W, int H, GLenum f, int lv) { destroy(); target = GL_TEXTURE_2D; w = W; h = H; d = 1; fmt = f; levels = lv; glCreateTextures(target, 1, &id); glTextureStorage2D(id, lv, f, W, H); filter(lv > 1 ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR, GL_LINEAR); wrap(GL_CLAMP_TO_EDGE); }
void Texture::createArray(int W, int H, int n, GLenum f, int lv) { destroy(); target = GL_TEXTURE_2D_ARRAY; w = W; h = H; d = n; fmt = f; levels = lv; glCreateTextures(target, 1, &id); glTextureStorage3D(id, lv, f, W, H, n); filter(lv > 1 ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR, GL_LINEAR); wrap(GL_REPEAT); }
void Texture::create3D(int W, int H, int D, GLenum f, int lv) { destroy(); target = GL_TEXTURE_3D; w = W; h = H; d = D; fmt = f; levels = lv; glCreateTextures(target, 1, &id); glTextureStorage3D(id, lv, f, W, H, D); filter(lv > 1 ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR, GL_LINEAR); wrap(GL_CLAMP_TO_EDGE); }
void Texture::createCube(int S, GLenum f, int lv) { destroy(); target = GL_TEXTURE_CUBE_MAP; w = h = S; d = 6; fmt = f; levels = lv; glCreateTextures(target, 1, &id); glTextureStorage2D(id, lv, f, S, S); filter(lv > 1 ? GL_LINEAR_MIPMAP_LINEAR : GL_LINEAR, GL_LINEAR); wrap(GL_CLAMP_TO_EDGE); }
void Texture::aniso(float a) const { glTextureParameterf(id, GL_TEXTURE_MAX_ANISOTROPY, minv(a, gMaxAniso)); }

void Fbo::create(std::initializer_list<const Texture*> color, const Texture* depth) {
    destroy(); glCreateFramebuffers(1, &id); std::vector<GLenum> att; int i = 0;
    for (const Texture* t : color) { glNamedFramebufferTexture(id, GL_COLOR_ATTACHMENT0 + (GLenum)i, t->id, 0); att.push_back(GL_COLOR_ATTACHMENT0 + (GLenum)i); w = t->w; h = t->h; i++; }
    if (depth) { glNamedFramebufferTexture(id, GL_DEPTH_ATTACHMENT, depth->id, 0); w = depth->w; h = depth->h; }
    if (att.empty()) { glNamedFramebufferDrawBuffer(id, GL_NONE); glNamedFramebufferReadBuffer(id, GL_NONE); } else glNamedFramebufferDrawBuffers(id, (GLsizei)att.size(), att.data());
    GLenum s = glCheckNamedFramebufferStatus(id, GL_FRAMEBUFFER); if (s != GL_FRAMEBUFFER_COMPLETE) LOGE("framebuffer incompleto 0x%x", s);
}
void Fbo::attachLayer(GLenum att, const Texture& t, int level, int layer) {
    if (!id) glCreateFramebuffers(1, &id);
    glNamedFramebufferTextureLayer(id, att, t.id, level, layer); w = maxv(1, t.w >> level); h = maxv(1, t.h >> level);
}

// ---------- Sombreadores ----------
static bool loadSrc(const std::string& f, std::string& out, std::set<std::string>& seen, int depth) {
    std::string s; if (!fs::readText(fs::data("sombreadores/" + f), s)) { LOGE("no se pudo leer el sombreador %s", f.c_str()); return false; }
    if (depth > 12) return false;
    size_t p = 0; int ln = 1;
    while (p < s.size()) {
        size_t e = s.find('\n', p); if (e == std::string::npos) e = s.size(); std::string_view l(s.data() + p, e - p);
        if (l.rfind("#include", 0) == 0) { size_t a = l.find('"'), b = l.rfind('"'); std::string inc(l.substr(a + 1, b - a - 1)); if (seen.insert(inc).second) { if (!loadSrc(inc, out, seen, depth + 1)) return false; } out += strf("#line %d\n", ln + 1); }
        else { out.append(l); out += '\n'; }
        p = e + 1; ln++;
    }
    return true;
}
static GLuint compile(GLenum t, const std::string& file, const std::string& defs) {
    std::string src = "#version 450 core\n"; size_t p = 0;
    while (p < defs.size()) { size_t e = defs.find(';', p); if (e == std::string::npos) e = defs.size(); std::string d = defs.substr(p, e - p); if (!d.empty()) { size_t q = d.find('='); src += "#define " + (q == std::string::npos ? d + " 1" : d.substr(0, q) + " " + d.substr(q + 1)) + "\n"; } p = e + 1; }
    src += t == GL_VERTEX_SHADER ? "#define VERTEX 1\n" : t == GL_FRAGMENT_SHADER ? "#define FRAGMENT 1\n" : "#define COMPUTE 1\n"; src += "#line 1\n";
    std::set<std::string> seen; if (!loadSrc(file, src, seen, 0)) return 0;
    GLuint s = glCreateShader(t); const char* c = src.c_str(); glShaderSource(s, 1, &c, nullptr); glCompileShader(s); GLint ok; glGetShaderiv(s, GL_COMPILE_STATUS, &ok);
    if (!ok) { char b[4096]; glGetShaderInfoLog(s, sizeof b, nullptr, b); LOGE("error en %s [%s]:\n%s", file.c_str(), defs.c_str(), b); glDeleteShader(s); return 0; }
    return s;
}
bool Shader::build() {
    GLuint p = glCreateProgram(), a = 0, b = 0;
    if (!cs.empty()) { a = compile(GL_COMPUTE_SHADER, cs, defines); if (!a) { glDeleteProgram(p); return false; } glAttachShader(p, a); }
    else { a = compile(GL_VERTEX_SHADER, vs, defines); b = compile(GL_FRAGMENT_SHADER, fs, defines); if (!a || !b) { glDeleteProgram(p); return false; } glAttachShader(p, a); glAttachShader(p, b); }
    glLinkProgram(p); GLint ok; glGetProgramiv(p, GL_LINK_STATUS, &ok); glDeleteShader(a); if (b) glDeleteShader(b);
    if (!ok) { char l[4096]; glGetProgramInfoLog(p, sizeof l, nullptr, l); LOGE("error al enlazar %s:\n%s", name.c_str(), l); glDeleteProgram(p); return false; }
    if (prog) glDeleteProgram(prog); prog = p; locs_.clear(); return true;
}
int Shader::loc(const char* n) { auto it = locs_.find(n); if (it != locs_.end()) return it->second; int l = glGetUniformLocation(prog, n); locs_[n] = l; return l; }
ShaderLib& ShaderLib::get() { static ShaderLib s; return s; }
Shader& ShaderLib::gfx(const std::string& v, const std::string& f, const std::string& d) {
    auto& s = all_[v + "|" + f + "|" + d]; if (!s) { s = std::make_unique<Shader>(); s->vs = v; s->fs = f; s->defines = d; s->name = v + "+" + f; if (!s->build()) { errors++; s->prog = 0; } } return *s;
}
Shader& ShaderLib::compute(const std::string& c, const std::string& d) {
    auto& s = all_[c + "||" + d]; if (!s) { s = std::make_unique<Shader>(); s->cs = c; s->defines = d; s->name = c; if (!s->build()) { errors++; s->prog = 0; } } return *s;
}
int ShaderLib::reload() { int bad = 0; for (auto& p : all_) if (!p.second->build()) bad++; LOGI("sombreadores recargados (%d con error)", bad); return bad; }

void GpuTimer::begin() { if (!init) { glCreateQueries(GL_TIMESTAMP, 4, q[0]); glCreateQueries(GL_TIMESTAMP, 4, q[1]); init = true; } glQueryCounter(q[0][f & 3], GL_TIMESTAMP); }
void GpuTimer::end() { glQueryCounter(q[1][f & 3], GL_TIMESTAMP); f++; if (f >= 4) { GLint av = 0; glGetQueryObjectiv(q[1][f & 3], GL_QUERY_RESULT_AVAILABLE, &av); if (av) { GLuint64 a, b; glGetQueryObjectui64v(q[0][f & 3], GL_QUERY_RESULT, &a); glGetQueryObjectui64v(q[1][f & 3], GL_QUERY_RESULT, &b); ms = ms * 0.9 + (double)(b - a) * 1e-6 * 0.1; } } }

// ---------- Imagenes ----------
// Las imagenes del paquete liviano van con ondas: cuadrados de N x N por filas (IGFO) y al final "IGFR", el ancho y el alto
static bool enOndas(const u8* d, size_t n, Image& im, int comps) {
    u32 wh[2]; if (n < 40 || memcmp(d + n - 12, "IGFR", 4)) return false; memcpy(wh, d + n - 8, 8); Fotos F; if (!leeFotos(std::vector<u8>(d, d + n), F)) return false; const int W = (int)wh[0], H = (int)wh[1], N = F.n, C = F.canales, nx = (W + N - 1) / N, ny = (H + N - 1) / N; if (W < 1 || H < 1 || W > 16384 || H > 16384 || F.capas != nx * ny) return false;
    im.w = W; im.h = H; im.n = comps ? comps : C; im.px.resize((size_t)W * H * im.n); Jobs::get().parallelFor(H, 64, [&](int a, int b) { for (int y = a; y < b; y++) for (int x = 0; x < W; x++) { const u8* s = F.capa(y / N * nx + x / N) + ((size_t)(y % N) * N + (size_t)(x % N)) * C; u8* o = &im.px[((size_t)y * W + x) * im.n]; const int g = C < 3 ? s[0] : (s[0] * 77 + s[1] * 150 + s[2] * 29) >> 8; if (im.n < 3) { o[0] = (u8)g; if (im.n == 2) o[1] = 255; } else { for (int c = 0; c < 3; c++) o[c] = C < 3 ? s[0] : s[c]; if (im.n == 4) o[3] = C == 4 ? s[3] : 255; } } }); return true;
}
bool readImage(const std::string& path, std::vector<u8>& b) { if (fs::read(path, b)) return true; const size_t p = path.rfind('.'); return p != std::string::npos && fs::read(path.substr(0, p) + ".igf", b); }
bool decodeImage(const u8* d, size_t n, Image& im, int comps) {
    if (n > 4 && !memcmp(d, "IGFO", 4)) return enOndas(d, n, im, comps);
    int w, h, c; u8* p = stbi_load_from_memory(d, (int)n, &w, &h, &c, comps); if (!p) return false;
    im.w = w; im.h = h; im.n = comps ? comps : c; im.px.assign(p, p + (size_t)w * h * im.n); stbi_image_free(p); return true;
}
bool loadImage(const std::string& path, Image& im, int comps) { std::vector<u8> b; if (!readImage(path, b)) return false; return decodeImage(b.data(), b.size(), im, comps); }
static void wr(void* c, void* d, int n) { auto* v = (std::vector<u8>*)c; v->insert(v->end(), (u8*)d, (u8*)d + n); }
bool savePNG(const std::string& path, int w, int h, int c, const u8* px, bool flip) {
    std::vector<u8> f, out; if (flip) { f.resize((size_t)w * h * c); for (int y = 0; y < h; y++) memcpy(&f[(size_t)y * w * c], px + (size_t)(h - 1 - y) * w * c, (size_t)w * c); px = f.data(); }
    stbi_write_png_compression_level = 6; if (!stbi_write_png_to_func(wr, &out, w, h, c, px, w * c)) return false; return fs::writeAtomic(path, out.data(), out.size());
}
bool saveJPG(const std::string& path, int w, int h, int c, const u8* px, int q) { std::vector<u8> out; if (!stbi_write_jpg_to_func(wr, &out, w, h, c, px, q)) return false; return fs::writeAtomic(path, out.data(), out.size()); }

// BC7, modo 6: una recta de color por bloque, con extremos de 8 bits y 16 pasos, y transparencia incluida. El doble de grande que BC1 pero sin bloques ni bandas en lo liso (el mar de noche, el cielo).
static void bc7Block(u8* o, const u8* b) {
    static const int W[16] = {0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64}; float m[4] = {}, q[16][4], C[10] = {}; for (int i = 0; i < 16; i++) for (int c = 0; c < 4; c++) m[c] += b[i * 4 + c] / 16.f;
    for (int i = 0; i < 16; i++) { for (int c = 0; c < 4; c++) q[i][c] = b[i * 4 + c] - m[c]; const float* v = q[i]; int k = 0; for (int c = 0; c < 4; c++) for (int d = c; d < 4; d++) C[k++] += v[c] * v[d]; }
    float x[4] = {.6f, .7f, .55f, .4f}; for (int it = 0; it < 6; it++) { float y[4] = {C[0] * x[0] + C[1] * x[1] + C[2] * x[2] + C[3] * x[3], C[1] * x[0] + C[4] * x[1] + C[5] * x[2] + C[6] * x[3], C[2] * x[0] + C[5] * x[1] + C[7] * x[2] + C[8] * x[3], C[3] * x[0] + C[6] * x[1] + C[8] * x[2] + C[9] * x[3]}; float l = std::sqrt(y[0] * y[0] + y[1] * y[1] + y[2] * y[2] + y[3] * y[3]); if (l < 1e-6f) break; for (int c = 0; c < 4; c++) x[c] = y[c] / l; }
    float lo = 1e9f, hi = -1e9f, t[16]; for (int i = 0; i < 16; i++) { t[i] = q[i][0] * x[0] + q[i][1] * x[1] + q[i][2] * x[2] + q[i][3] * x[3]; lo = minv(lo, t[i]); hi = maxv(hi, t[i]); }
    int E[2][4], P[2] = {}; auto pone = [&](int e, const float* v) { float be = 1e30f; for (int p = 0; p < 2; p++) { int r[4]; float er = 0; for (int c = 0; c < 4; c++) { r[c] = clampv((int)std::lround((v[c] - p) * .5f), 0, 127); float d = (float)(r[c] * 2 + p) - v[c]; er += d * d; } if (er < be) { be = er; P[e] = p; for (int c = 0; c < 4; c++) E[e][c] = r[c]; } } };
    float A[4], B[4]; for (int c = 0; c < 4; c++) { A[c] = m[c] + x[c] * lo; B[c] = m[c] + x[c] * hi; } int id[16];
    for (int it = 0; it < 2; it++) {
        pone(0, A); pone(1, B); float a[4], d[4], dd = 0; for (int c = 0; c < 4; c++) { a[c] = (float)(E[0][c] * 2 + P[0]); d[c] = (float)(E[1][c] * 2 + P[1]) - a[c]; dd += d[c] * d[c]; } for (int i = 0; i < 16; i++) { float s = 0; for (int c = 0; c < 4; c++) s += (b[i * 4 + c] - a[c]) * d[c]; id[i] = dd > 0 ? clampv((int)(s / dd * 15 + .5f), 0, 15) : 0; }
        if (it || dd <= 0) break; float aa = 0, ab = 0, bb = 0, ax[4] = {}, bx[4] = {}; for (int i = 0; i < 16; i++) { float w = W[id[i]] / 64.f, u = 1 - w; aa += u * u; ab += u * w; bb += w * w; for (int c = 0; c < 4; c++) { ax[c] += u * b[i * 4 + c]; bx[c] += w * b[i * 4 + c]; } } float de = aa * bb - ab * ab; if (de < 1e-4f) break; for (int c = 0; c < 4; c++) { A[c] = clampv((ax[c] * bb - bx[c] * ab) / de, 0.f, 255.f); B[c] = clampv((bx[c] * aa - ax[c] * ab) / de, 0.f, 255.f); } }   // extremos por minimos cuadrados
    if (id[0] > 7) { for (int c = 0; c < 4; c++) std::swap(E[0][c], E[1][c]); std::swap(P[0], P[1]); for (int& i : id) i = 15 - i; }
    u64 v[2] = {}; int k = 0; auto mete = [&](u64 a, int n) { v[k >> 6] |= a << (k & 63); if ((k & 63) + n > 64) v[1] |= a >> (64 - (k & 63)); k += n; }; mete(64, 7); for (int c = 0; c < 4; c++) { mete((u64)E[0][c], 7); mete((u64)E[1][c], 7); } mete((u64)P[0], 1); mete((u64)P[1], 1); for (int i = 0; i < 16; i++) mete((u64)id[i], i ? 4 : 3); memcpy(o, v, 16);
}
std::vector<u8> compressBC(const u8* px, int w, int h, int mode) {
    int bw = maxv(1, (w + 3) / 4), bh = maxv(1, (h + 3) / 4), bs = mode == 1 ? 8 : 16; std::vector<u8> out((size_t)bw * bh * bs);
    auto rows = [&](int a, int b) {
        for (int by = a; by < b; by++) for (int bx = 0; bx < bw; bx++) {
            u8 blk[64]; for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) memcpy(blk + (y * 4 + x) * 4, px + ((size_t)minv(by * 4 + y, h - 1) * w + minv(bx * 4 + x, w - 1)) * 4, 4);
            u8* o = &out[((size_t)by * bw + bx) * bs];
            if (mode == 5) { u8 rg[32]; for (int i = 0; i < 16; i++) { rg[i * 2] = blk[i * 4]; rg[i * 2 + 1] = blk[i * 4 + 1]; } stb_compress_bc5_block(o, rg); }
            else if (mode == 7) bc7Block(o, blk); else stb_compress_dxt_block(o, blk, mode == 3, STB_DXT_NORMAL);
        }
    };
    if (bh > 32) Jobs::get().parallelFor(bh, 16, rows); else rows(0, bh);
    return out;
}
std::vector<u8> compressBC4(const u8* px, int w, int h) {
    const int bw = maxv(1, (w + 3) / 4), bh = maxv(1, (h + 3) / 4); std::vector<u8> o((size_t)bw * bh * 8); for (int by = 0; by < bh; by++) for (int bx = 0; bx < bw; bx++) { u8 b[16]; for (int y = 0; y < 4; y++) for (int x = 0; x < 4; x++) b[y * 4 + x] = px[(size_t)minv(by * 4 + y, h - 1) * w + minv(bx * 4 + x, w - 1)]; stb_compress_bc4_block(&o[((size_t)by * bw + bx) * 8], b); } return o;
}
std::vector<u8> downsample2(const u8* s, int w, int h, bool srgb) {
    static float lut[256]; static bool init = false; if (!init) { for (int i = 0; i < 256; i++) lut[i] = srgbToLin(i / 255.f); init = true; }
    int W = maxv(1, w / 2), H = maxv(1, h / 2); std::vector<u8> o((size_t)W * H * 4);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        const u8* p[4] = {s + ((size_t)minv(y * 2, h - 1) * w + minv(x * 2, w - 1)) * 4, s + ((size_t)minv(y * 2, h - 1) * w + minv(x * 2 + 1, w - 1)) * 4, s + ((size_t)minv(y * 2 + 1, h - 1) * w + minv(x * 2, w - 1)) * 4, s + ((size_t)minv(y * 2 + 1, h - 1) * w + minv(x * 2 + 1, w - 1)) * 4};
        u8* q = &o[((size_t)y * W + x) * 4];
        for (int c = 0; c < 4; c++) {
            if (srgb && c < 3) { float l = (lut[p[0][c]] + lut[p[1][c]] + lut[p[2][c]] + lut[p[3][c]]) * 0.25f; l = l <= 0.0031308f ? l * 12.92f : 1.055f * std::pow(l, 1 / 2.4f) - 0.055f; q[c] = (u8)(l * 255 + 0.5f); }
            else q[c] = (u8)((p[0][c] + p[1][c] + p[2][c] + p[3][c] + 2) / 4);
        }
    }
    return o;
}
std::vector<u8> normalDownsample2(const u8* s, int w, int h) {
    int W = maxv(1, w / 2), H = maxv(1, h / 2); std::vector<u8> o((size_t)W * H * 4);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        vec3 n; for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) { const u8* p = s + ((size_t)minv(y * 2 + j, h - 1) * w + minv(x * 2 + i, w - 1)) * 4; float a = p[0] / 127.5f - 1, b = p[1] / 127.5f - 1; n += vec3(a, b, std::sqrt(maxv(0.f, 1 - a * a - b * b))); }
        n = normalize(n); u8* q = &o[((size_t)y * W + x) * 4]; q[0] = (u8)((n.x * 0.5f + 0.5f) * 255 + 0.5f); q[1] = (u8)((n.y * 0.5f + 0.5f) * 255 + 0.5f); q[2] = 255; q[3] = 255;
    }
    return o;
}

} // namespace ig

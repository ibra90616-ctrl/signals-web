// Ignis — envoltorios finos sobre OpenGL: buffers, texturas, framebuffers y sombreadores.
#pragma once
#include "gfx/gl.h"
#include "core/core.h"

namespace ig {

struct Buffer {
    GLuint id = 0; size_t size = 0;
    void create(size_t n, const void* d = nullptr, GLenum usage = GL_STATIC_DRAW) { if (!id) glCreateBuffers(1, &id); glNamedBufferData(id, (GLsizeiptr)n, d, usage); size = n; }
    void stream(const void* d, size_t n) { if (!id) glCreateBuffers(1, &id); if (n > size || n * 4 < size) size = n + n / 4 + 256; glNamedBufferData(id, (GLsizeiptr)size, nullptr, GL_STREAM_DRAW); if (n) glNamedBufferSubData(id, 0, (GLsizeiptr)n, d); }
    void update(size_t off, size_t n, const void* d) { glNamedBufferSubData(id, (GLintptr)off, (GLsizeiptr)n, d); }
    void bindBase(GLenum tgt, GLuint slot) const { glBindBufferBase(tgt, slot, id); }
    void destroy() { if (id) glDeleteBuffers(1, &id); id = 0; size = 0; }
};

struct Texture {
    GLuint id = 0; GLenum target = GL_TEXTURE_2D; int w = 0, h = 0, d = 1, levels = 1; GLenum fmt = 0;
    void create2D(int W, int H, GLenum f, int lv = 1);
    void createArray(int W, int H, int layers, GLenum f, int lv = 1);
    void create3D(int W, int H, int D, GLenum f, int lv = 1);
    void createCube(int S, GLenum f, int lv = 1);
    void filter(GLenum mn, GLenum mg) const { glTextureParameteri(id, GL_TEXTURE_MIN_FILTER, (GLint)mn); glTextureParameteri(id, GL_TEXTURE_MAG_FILTER, (GLint)mg); }
    void wrap(GLenum w) const { glTextureParameteri(id, GL_TEXTURE_WRAP_S, (GLint)w); glTextureParameteri(id, GL_TEXTURE_WRAP_T, (GLint)w); glTextureParameteri(id, GL_TEXTURE_WRAP_R, (GLint)w); }
    void aniso(float a) const;
    void bind(int unit) const { glBindTextureUnit((GLuint)unit, id); }
    void destroy() { if (id) glDeleteTextures(1, &id); id = 0; }
    static int mips(int s) { int n = 1; while (s > 1) { s >>= 1; n++; } return n; }
};

struct Fbo {
    GLuint id = 0; int w = 0, h = 0;
    void create(std::initializer_list<const Texture*> color, const Texture* depth = nullptr);
    void attachLayer(GLenum att, const Texture& t, int level, int layer);
    void attachLayer2D(const Texture& t, int level) { if (!id) glCreateFramebuffers(1, &id); glNamedFramebufferTexture(id, GL_COLOR_ATTACHMENT0, t.id, level); glNamedFramebufferDrawBuffer(id, GL_COLOR_ATTACHMENT0); w = maxv(1, t.w >> level); h = maxv(1, t.h >> level); }
    void bind() const { glBindFramebuffer(GL_FRAMEBUFFER, id); glViewport(0, 0, w, h); }
    void destroy() { if (id) glDeleteFramebuffers(1, &id); id = 0; }
};

// Programa GLSL. Los archivos viven en datos/sombreadores y admiten #include "x.glsl".
class Shader : NoCopy {
public:
    GLuint prog = 0; std::string name;
    void use() const { glUseProgram(prog); }
    int loc(const char* n);
    void set(const char* n, int v) { glProgramUniform1i(prog, loc(n), v); }
    void set(const char* n, bool v) { glProgramUniform1i(prog, loc(n), v); }
    void setu(const char* n, u32 v) { glProgramUniform1ui(prog, loc(n), v); }
    void set(const char* n, float v) { glProgramUniform1f(prog, loc(n), v); }
    void set(const char* n, double v) { glProgramUniform1f(prog, loc(n), (float)v); }
    void set(const char* n, const vec2& v) { glProgramUniform2fv(prog, loc(n), 1, &v.x); }
    void set(const char* n, const ivec2& v) { glProgramUniform2iv(prog, loc(n), 1, &v.x); }
    void set(const char* n, const vec3& v) { glProgramUniform3fv(prog, loc(n), 1, &v.x); }
    void set(const char* n, const vec4& v) { glProgramUniform4fv(prog, loc(n), 1, &v.x); }
    void set(const char* n, const vec4* v, int c) { glProgramUniform4fv(prog, loc(n), c, &v->x); }
    void set(const char* n, const mat3& m) { glProgramUniformMatrix3fv(prog, loc(n), 1, GL_FALSE, &m.c[0].x); }
    void set(const char* n, const mat4& m) { glProgramUniformMatrix4fv(prog, loc(n), 1, GL_FALSE, m.data()); }
    void set(const char* n, const mat4* m, int c) { glProgramUniformMatrix4fv(prog, loc(n), c, GL_FALSE, m->data()); }
    bool build();   // (re)compila; si falla conserva el programa anterior
    std::string vs, fs, cs, defines;
private:
    std::unordered_map<std::string, int> locs_;
};

class ShaderLib {
public:
    static ShaderLib& get();
    // vs/fs relativos a datos/sombreadores. defines: "A;B=2".
    Shader& gfx(const std::string& vs, const std::string& fs, const std::string& defines = "");
    Shader& compute(const std::string& cs, const std::string& defines = "");
    int reload();   // recompila todo (desarrollo); devuelve cuantos fallaron
    int errors = 0;
private:
    std::map<std::string, std::unique_ptr<Shader>> all_;
};

int masCerca(const std::vector<dvec4>& q, const dvec3& cam, vec4* o, int max = 24);   // los que quedan mas cerca de la camara, relativos a ella: para pasarlos a un sombreador

struct GpuTimer {  // mide el coste de una pasada en GPU
    GLuint q[2][4]{}; int f = 0; bool init = false; double ms = 0;
    void begin(); void end();
};

struct Image { int w = 0, h = 0, n = 0; std::vector<u8> px; };
bool readImage(const std::string& path, std::vector<u8>& b);   // el archivo tal cual, o el mismo nombre en .igf (paquete liviano)
bool loadImage(const std::string& path, Image& im, int comps = 0);
bool decodeImage(const u8* d, size_t n, Image& im, int comps = 0);
bool savePNG(const std::string& path, int w, int h, int comps, const u8* px, bool flip);
bool saveJPG(const std::string& path, int w, int h, int comps, const u8* px, int q);
// Compresion por bloques en CPU (en paralelo). mode: 1=BC1, 5=BC5 (dos canales), 3=BC3
std::vector<u8> compressBC(const u8* rgba, int w, int h, int mode);
std::vector<u8> compressBC4(const u8* gris, int w, int h);   // un canal
std::vector<u8> downsample2(const u8* rgba, int w, int h, bool srgb);
std::vector<u8> normalDownsample2(const u8* rgba, int w, int h);

extern bool gSoftGL; // sin placa de video (pruebas): las texturas nuevas van sin comprimir, que por programa se leen diez veces mas rapido
extern GLuint gEmptyVao; // para triangulos de pantalla completa
inline void drawFullscreen() { glBindVertexArray(gEmptyVao); glDrawArrays(GL_TRIANGLES, 0, 3); }
void initDevice();

} // namespace ig

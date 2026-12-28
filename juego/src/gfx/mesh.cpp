#include "gfx/mesh.h"
#include <complex>

namespace ig {

MeshLib& MeshLib::get() { static MeshLib m; return m; }

// Deshace delta + planos de bytes (ver blender/ignis_export.py).
static bool unpackStream(const u8*& p, const u8* end, std::vector<u8>& out, size_t count, size_t stride) {
    if (end - p < 4) return false; u32 cn; memcpy(&cn, p, 4); p += 4; if ((size_t)(end - p) < cn) return false;
    std::vector<u8> t(count * stride); if (!t.empty() && !inflateZlib(p, cn, t.data(), t.size())) return false; p += cn; out.resize(t.size());
    for (size_t s = 0; s < stride; s++) { u8 acc = 0; const u8* q = t.data() + s * count; for (size_t i = 0; i < count; i++) { acc = (u8)(acc + q[i]); out[i * stride + s] = acc; } }
    return true;
}
// Version 3, la de los paquetes livianos: enteros, diferencia con el vertice de antes, el signo al final y un plano por byte. Un flujo por clase de dato para todo el archivo (ver herramientas/compactar.py).
struct Flujo {
    std::vector<u8> d; size_t p = 0;
    bool abre(const u8*& q, const u8* e) { if (e - q < 8) return false; u32 a, b; memcpy(&a, q, 4); memcpy(&b, q + 4, 4); q += 8; if ((size_t)(e - q) < b || a > 1u << 30) return false; d.resize(a); bool ok = !a || inflateZlib(q, b, d.data(), a); q += b; return ok; }
    bool lee(int bytes, int comp, size_t n, std::vector<i32>& o, bool suma = true) {   // deja n filas de 'comp' numeros
        size_t t = (size_t)bytes * comp * n; if (bytes < 1 || bytes > 4 || d.size() - p < t) return false; const u8* s = d.data() + p; p += t; o.resize(n * comp);
        for (int c = 0; c < comp; c++) { i32 a = 0; for (size_t i = 0; i < n; i++) { u32 u = 0; for (int j = 0; j < bytes; j++) u |= (u32)s[(size_t)(j * comp + c) * n + i] << (8 * j); i32 v = (i32)((u >> 1) ^ (0u - (u & 1))); o[i * comp + c] = suma ? a = (i32)((u32)a + (u32)v) : v; } }
        return true;
    }
};
// En los paquetes livianos no viajan las tangentes: se calculan como en Blender (promedio de los triangulos vecinos pesado por el angulo de la esquina) y se suma el giro guardado donde no coincide. Mismas cuentas que 'giros' en herramientas/compactar.py.
static void tangentes(Vertex* v, size_t nv, const u32* ix, size_t ni, const std::vector<i32>& giro) {
    std::vector<dvec3> N(nv), T(nv, dvec3(0, 0, 0)); auto uno = [](const dvec3& x) { const double l = length(x); return l > 1e-12 ? x / l : dvec3(0, 0, 0); };
    for (size_t i = 0; i < nv; i++) { double x = (i16)(v[i].nrm & 0xFFFF) / 32767., y = (i16)(v[i].nrm >> 16) / 32767.; const double z = 1 - std::abs(x) - std::abs(y); if (z < 0) { const double a = (1 - std::abs(y)) * (x >= 0 ? 1 : -1), b = (1 - std::abs(x)) * (y >= 0 ? 1 : -1); x = a; y = b; } N[i] = uno(dvec3(x, y, z)); }
    for (size_t i = 0; i + 2 < ni; i += 3) {
        const u32* k = ix + i; const dvec3 p[3] = {dvec3(v[k[0]].pos), dvec3(v[k[1]].pos), dvec3(v[k[2]].pos)}; const vec2 &a = v[k[0]].uv, &b = v[k[1]].uv, &c = v[k[2]].uv;
        const double u1 = (double)b.x - a.x, v1 = (double)b.y - a.y, u2 = (double)c.x - a.x, v2 = (double)c.y - a.y, ar = u1 * v2 - v1 * u2; if (std::abs(ar) < 1e-14) continue; const dvec3 d = uno(((p[1] - p[0]) * v2 - (p[2] - p[0]) * v1) * (ar < 0 ? -1. : 1.));
        for (int e = 0; e < 3; e++) { const dvec3 n = N[k[e]]; auto pr = [&](const dvec3& x) { return uno(x - n * dot(x, n)); }; T[k[e]] = T[k[e]] + pr(d) * std::acos(clampv(dot(pr(p[(e + 1) % 3] - p[e]), pr(p[(e + 2) % 3] - p[e])), -1., 1.)); }
    }
    for (size_t i = 0; i < nv; i++) { const dvec3 n = N[i]; const double l = length(T[i]); const dvec3 b = l > 1e-6 ? T[i] / l : uno(cross(std::abs(n.z) < .9 ? dvec3(0, 0, 1) : dvec3(1, 0, 0), n)); const double g = giro[i] * (PI / 128); v[i].tan = octEncode(vec3(b * std::cos(g) + cross(n, b) * std::sin(g))); }
}
static vec3 jv3(const Json& j) { return {(float)j[(size_t)0].num(), (float)j[1].num(), (float)j[2].num()}; }

bool MeshLib::parse(const std::string& file, Pack& P) const {   // sin tocar nada compartido: se puede llamar desde varios hilos
    std::vector<u8> b; std::string path = !file.empty() && (file[0] == '/' || file.find(':') == 1) ? file : fs::data("modelos/" + file);
    if (!fs::read(path, b) || b.size() < 16 || memcmp(b.data(), "IGMP", 4)) { LOGW("paquete de modelos no disponible: %s", file.c_str()); return false; }
    u32 ver, jl, jc; memcpy(&ver, &b[4], 4); memcpy(&jl, &b[8], 4); memcpy(&jc, &b[12], 4);
    std::string js(jl, 0); if (!inflateZlib(&b[16], jc, (u8*)js.data(), jl)) { LOGE("%s: cabecera danada", file.c_str()); return false; }
    Json root; std::string err; if (!Json::parse(js, root, &err)) { LOGE("%s: %s", file.c_str(), err.c_str()); return false; }
    // Traduccion de materiales por nombre
    std::vector<int> mm; for (auto& m : root["materiales"].arr()) { int id = matId(m.str()); if (id < 0) { LOGW("%s: material desconocido '%s'", file.c_str(), m.str().c_str()); id = 0; } mm.push_back(id); }
    const u8* p = &b[16 + jc]; const u8* end = b.data() + b.size(); auto& v_ = P.v; auto& i_ = P.i;
    Flujo F2[7]; std::vector<i32> X[7]; std::vector<u8> calco; if (ver != 1 && ver != 3) { LOGE("%s: es de otra version del juego", file.c_str()); return false; }
    const float pasoUv = std::ldexp(1.f, -(int)root["uv"].num(11)); const double pasoCol = root["col"].num(8.5); if (ver == 3) { for (auto& c : root["calco"].arr()) calco.push_back((u8)(c.num() > 0)); for (auto& f : F2) if (!f.abre(p, end)) { LOGE("%s: datos danados", file.c_str()); return false; } }
    for (auto& jm : root["mallas"].arr()) {
        auto m = std::make_unique<Mesh>(); m->name = jm["n"].str(); m->baseLen = (float)jm["largo"].num(); m->extra = jm["x"];
        for (auto& l : jm["lod"].arr()) {
            u32 nv = (u32)l["v"].num(), ni = (u32)l["i"].num(); std::vector<u8> vb8, ib8;
            if (ver == 3) {
                auto& k = l["k"]; if (k.size() != 10) return false; static const int comp[6] = {3, 2, 1, 2, 4, 3}; bool ok = true; for (int c = 0; c < 6; c++) ok = ok && F2[c].lee((int)k[(size_t)(3 + c)].num(), comp[c], nv, X[c], c != 2); ok = ok && F2[6].lee((int)k[9].num(), 1, ni, X[6], false); if (!ok) { LOGE("%s: malla danada %s", file.c_str(), m->name.c_str()); return false; }
                const float pp = std::ldexp(1.f, (int)k[(size_t)0].num()); const int en = (int)k[1].num(); vb8.resize(nv * sizeof(Vertex)); ib8.resize((size_t)ni * 4); Vertex* o = (Vertex*)vb8.data(); u32* oi = (u32*)ib8.data(); auto par = [](const i32* a, int e) { return (u32)(u16)(i16)clampv(a[0] * e, -32767, 32767) | (u32)(u16)(i16)clampv(a[1] * e, -32767, 32767) << 16; };
                for (size_t i = 0; i < nv; i++) {
                    Vertex& q = o[i]; const i32 *a = &X[0][i * 3], *c = &X[4][i * 4], *t = &X[5][i * 3]; q.pos = vec3((float)a[0] * pp, (float)a[1] * pp, (float)a[2] * pp); q.nrm = par(&X[1][i * 2], en); q.tan = 0; q.mat = (u8)t[0]; q.zone = (u8)t[1]; q.flags = (u8)t[2]; q.mat2 = 0;
                    const float uu = q.mat < calco.size() && calco[q.mat] ? 1 / 65536.f : pasoUv; q.uv = vec2((float)X[3][i * 2] * uu, (float)X[3][i * 2 + 1] * uu); auto oct = [pasoCol](i32 x) { return (u32)clampv((i32)std::nearbyint(x * pasoCol), 0, 255); }; q.color = oct(c[0]) | oct(c[1]) << 8 | (u32)(u8)c[2] << 16 | (u32)(u8)c[3] << 24;
                }
                i64 alto = 0; for (size_t i = 0; i < ni; i++) { i64 v = alto - X[6][i]; if (v < 0 || v >= (i64)nv) { LOGE("%s: indice danado %s", file.c_str(), m->name.c_str()); return false; } oi[i] = (u32)v; alto = maxv(alto, v + 1); } tangentes(o, nv, oi, ni, X[2]);
            } else if (!unpackStream(p, end, vb8, nv, sizeof(Vertex)) || !unpackStream(p, end, ib8, ni, 4)) { LOGE("%s: malla danada %s", file.c_str(), m->name.c_str()); return false; }
            if (m->lods >= 4) continue;
            MeshLod& L = m->lod[m->lods++]; L.baseVertex = (u32)v_.size(); L.firstIndex = (u32)i_.size(); L.count = ni; L.verts = nv; L.err = (float)l["e"].num();
            size_t a = v_.size(); v_.resize(a + nv); memcpy((void*)&v_[a], vb8.data(), vb8.size()); size_t c = i_.size(); i_.resize(c + ni); memcpy(&i_[c], ib8.data(), ib8.size());
            for (size_t k = a; k < v_.size(); k++) { Vertex& q = v_[k]; q.material(q.mat < mm.size() ? mm[q.mat] : 0); if (m->lods == 1) m->box.add(q.pos); u32 fl = mats[(size_t)q.material()].flags; if (fl & (MF_GLASS | MF_WATER)) m->blend = true; if (fl & MF_DECAL) m->decal = true; if (fl & MF_PAINT) m->paintable = true; }
        }
        for (int l = 1; l < 4; l++) for (int q = 1; q < m->lods; q++) { const float e = m->lod[q].err; if ((e <= 0 ? q : e > .3f ? 1 : e > .14f ? 2 : 3) <= l) m->nivel[l] = (u8)q; }
        m->center = m->box.center(); m->radius = length(m->box.ext()); m->kmin = (float)m->extra["kmin"].num(0); m->centered = m->extra["centrada"].num(0) > 0; m->axX = m->extra["eje"].str() == "x"; if (m->axX) for (int q = 0; q < m->lods; q++) for (u32 w = 0; w < m->lod[q].verts; w++) v_[m->lod[q].baseVertex + w].flags |= 4;
        for (auto& s : jm["enganches"].arr()) { Socket k; k.axX = m->axX; k.name = s["n"].str(); k.pos = jv3(s["p"]); auto& r = s["r"]; if (r.size() == 4) k.rot = quat((float)r[(size_t)0].num(), (float)r[1].num(), (float)r[2].num(), (float)r[3].num()); k.size = (float)s["s"].num();
            const Json& z = m->extra["zonas"][k.name.c_str()]; if (!z.isNull()) k.zone = (float)z.num(); else if (m->baseLen > 0 && m->lods) { const MeshLod& L = m->lod[0]; float best = 1e30f; for (u32 q = 0; q < L.verts; q++) { const Vertex& w = v_[L.baseVertex + q]; vec3 e = w.pos - k.pos; float d = dot(e, e); if (d < best) { best = d; k.zone = w.zone / 255.f; } } }   // sin dato: la del vertice mas cercano
            m->sockets.push_back(k); }
        for (auto& h : jm["casco"].arr()) m->hull.push_back(jv3(h));
        for (auto& h : jm["cajas"].arr()) { AABB a; a.lo = jv3(h[(size_t)0]); a.hi = jv3(h[1]); m->boxes.push_back(a); }
        // Triangulos de CPU para fragmentar: LOD mas ligero que tenga suficientes caras
        int fl = m->lods - 1; while (fl > 0 && m->lod[fl].count < 900) fl--;
        const MeshLod& F = m->lod[maxv(fl, 0)]; if (m->lods && F.count < 60000) { m->tris.reserve(F.count); for (u32 k = 0; k < F.count; k++) m->tris.push_back(v_[F.baseVertex + i_[F.firstIndex + k]].pos); }
        P.m.push_back(std::move(m));
    }
    size_t bar = file.find_last_of("/\\"); LOGI("modelos %s: %zu mallas, %.2f M vertices", file.c_str() + (bar == std::string::npos ? 0 : bar + 1), root["mallas"].size(), (double)v_.size() / 1e6); return true;
}
void MeshLib::append(Pack& P) {
    u32 a = (u32)v_.size(), c = (u32)i_.size(); v_.insert(v_.end(), P.v.begin(), P.v.end()); i_.insert(i_.end(), P.i.begin(), P.i.end());
    for (auto& m : P.m) { for (int k = 0; k < m->lods; k++) { m->lod[k].baseVertex += a; m->lod[k].firstIndex += c; } m->id = (int)meshes_.size(); if (byName_.count(m->name)) LOGW("modelo repetido: %s", m->name.c_str()); byName_[m->name] = m->id; meshes_.push_back(std::move(m)); } P = Pack();
}
bool MeshLib::loadPack(const std::string& file) { Pack P; bool ok = parse(file, P); append(P); return ok; }
void MeshLib::loadPacks(const std::vector<std::string>& files, const std::function<void(float)>& progress) {   // varios a la vez, pero siempre quedan en el orden de la lista
    int n = (int)files.size(), step = maxv(2, Jobs::get().threads() + 1); std::vector<Pack> P((size_t)n);
    for (int a = 0; a < n; a += step) { if (progress) progress((float)a / maxv(n, 1)); int b = minv(n, a + step); Jobs::get().parallelFor(b - a, 1, [&](int x, int y) { for (int i = x; i < y; i++) parse(files[(size_t)(a + i)], P[(size_t)(a + i)]); }); for (int i = a; i < b; i++) append(P[(size_t)i]); }
}
const Mesh* MeshLib::find(const std::string& n) const { auto it = byName_.find(n); return it == byName_.end() ? nullptr : meshes_[(size_t)it->second].get(); }
int MeshLib::matId(const std::string& n) const { for (size_t i = 0; i < mats.size(); i++) if (mats[i].name == n) return (int)i; return -1; }

void MeshLib::setupVao() {
    if (!vao) glCreateVertexArrays(1, &vao);
    glVertexArrayVertexBuffer(vao, 0, vb.id, 0, sizeof(Vertex)); glVertexArrayElementBuffer(vao, ib.id); glVertexArrayVertexBuffer(vao, 1, instIds.id, 0, 4); glVertexArrayBindingDivisor(vao, 1, 1);
    auto at = [&](GLuint i, int n, GLenum t, bool norm, GLuint off) { glEnableVertexArrayAttrib(vao, i); glVertexArrayAttribFormat(vao, i, n, t, norm, off); glVertexArrayAttribBinding(vao, i, 0); };
    at(0, 3, GL_FLOAT, false, offsetof(Vertex, pos)); at(1, 2, GL_SHORT, true, offsetof(Vertex, nrm)); at(2, 2, GL_SHORT, true, offsetof(Vertex, tan)); at(3, 2, GL_FLOAT, false, offsetof(Vertex, uv)); at(4, 4, GL_UNSIGNED_BYTE, true, offsetof(Vertex, color));
    glEnableVertexArrayAttrib(vao, 5); glVertexArrayAttribIFormat(vao, 5, 4, GL_UNSIGNED_BYTE, offsetof(Vertex, mat)); glVertexArrayAttribBinding(vao, 5, 0);
    glEnableVertexArrayAttrib(vao, 6); glVertexArrayAttribIFormat(vao, 6, 1, GL_UNSIGNED_INT, 0); glVertexArrayAttribBinding(vao, 6, 1);
}
void MeshLib::funde() { // cada auto del trafico con las ruedas puestas en sus enganches, en una sola malla ("<auto>__entero"): para los estacionados y los que andan lejos
    const size_t n = meshes_.size(); for (size_t i = 0; i < n; i++) {
        const Mesh& b = *meshes_[i]; if (b.name.compare(0, 8, "trafico_") || b.name.find("__") != std::string::npos || !b.lods) continue; auto m = std::make_unique<Mesh>(); m->name = b.name + "__entero"; m->lods = b.lods; m->blend = b.blend; m->decal = b.decal; m->paintable = b.paintable; m->box = b.box; memcpy(m->nivel, b.nivel, 4); bool hay = false;
        for (int l = 0; l < b.lods; l++) {
            const MeshLod B = b.lod[l]; MeshLod& L = m->lod[l]; L.baseVertex = (u32)v_.size(); L.firstIndex = (u32)i_.size(); L.err = B.err; auto copia = [&](const MeshLod& O) { const size_t a = v_.size(), c = i_.size(); v_.resize(a + O.verts); i_.resize(c + O.count); memcpy((void*)&v_[a], &v_[O.baseVertex], O.verts * sizeof(Vertex)); const u32 d = (u32)a - L.baseVertex; for (u32 k = 0; k < O.count; k++) i_[c + k] = i_[O.firstIndex + k] + d; return a; }; copia(B);
            for (auto& s : b.sockets) { if (s.name.compare(0, 6, "rueda_")) continue; const bool g = s.size > .4f; const Mesh* w = find(g ? "trafico_rueda_g" : "trafico_rueda"); if (!w || !w->lods) continue; hay = true; const float k = s.size / (g ? .48f : .32f), si = s.pos.x < 0 ? -1.f : 1.f; const size_t a = copia(w->lod[minv(l, w->lods - 1)]);
                auto gira = [si](u32& p) { float x = (float)(i16)(p & 0xffff) / 32767, y = (float)(i16)(p >> 16) / 32767, z = 1 - std::fabs(x) - std::fabs(y); if (z < 0) { const float t = x; x = (1 - std::fabs(y)) * (t < 0 ? -1.f : 1.f); y = (1 - std::fabs(t)) * (y < 0 ? -1.f : 1.f); } x *= si; y *= si; if (z < 0) { const float t = x; x = (1 - std::fabs(y)) * (t < 0 ? -1.f : 1.f); y = (1 - std::fabs(t)) * (y < 0 ? -1.f : 1.f); } auto q = [](float e) { return (u32)(u16)(i16)clampv((int)std::lround(e * 32767), -32767, 32767); }; p = q(x) | q(y) << 16; };
                for (size_t q = a; q < v_.size(); q++) { Vertex& v = v_[q]; v.pos = vec3(v.pos.x * si, v.pos.y * si, v.pos.z) * k + s.pos; if (si < 0) gira(v.nrm), gira(v.tan); if (!l) m->box.add(v.pos); } }
            L.verts = (u32)v_.size() - L.baseVertex; L.count = (u32)i_.size() - L.firstIndex; }
        if (!hay) continue; m->center = m->box.center(); m->radius = length(m->box.ext()); m->id = (int)meshes_.size(); byName_[m->name] = m->id; meshes_.push_back(std::move(m)); }
}
void MeshLib::finish() {
    funde(); vUsed_ = v_.size(); iUsed_ = i_.size(); vCap_ = vUsed_ + 400000; iCap_ = iUsed_ + 1200000;
    vb.create(vCap_ * sizeof(Vertex)); ib.create(iCap_ * 4); if (vUsed_) { vb.update(0, vUsed_ * sizeof(Vertex), v_.data()); ib.update(0, iUsed_ * 4, i_.data()); }
    std::vector<u32> ids(1 << 17); for (u32 i = 0; i < ids.size(); i++) ids[i] = i; instIds.create(ids.size() * 4, ids.data());
    setupVao(); LOGI("geometria: %.1f M vertices, %.1f M indices (%.0f MB)", (double)vUsed_ / 1e6, (double)iUsed_ / 1e6, (double)(vUsed_ * sizeof(Vertex) + iUsed_ * 4) / 1e6);
    v_.clear(); v_.shrink_to_fit(); i_.clear(); i_.shrink_to_fit();
}
int MeshLib::addDynamic(const std::string& name, const std::vector<Vertex>& v, const std::vector<u32>& idx) {
    if (vUsed_ + v.size() > vCap_ || iUsed_ + idx.size() > iCap_) { // amplia copiando en GPU
        size_t nv = maxv(vCap_ * 3 / 2, vUsed_ + v.size() * 2), ni = maxv(iCap_ * 3 / 2, iUsed_ + idx.size() * 2); Buffer a, b; a.create(nv * sizeof(Vertex)); b.create(ni * 4);
        std::vector<u8> t(vUsed_ * sizeof(Vertex)); if (!t.empty()) { glGetNamedBufferSubData(vb.id, 0, (GLsizeiptr)t.size(), t.data()); a.update(0, t.size(), t.data()); }
        t.resize(iUsed_ * 4); if (!t.empty()) { glGetNamedBufferSubData(ib.id, 0, (GLsizeiptr)t.size(), t.data()); b.update(0, t.size(), t.data()); }
        vb.destroy(); ib.destroy(); vb = a; ib = b; vCap_ = nv; iCap_ = ni; setupVao();
    }
    auto m = std::make_unique<Mesh>(); m->name = name; m->id = (int)meshes_.size(); m->lods = 1; m->lod[0] = {(u32)vUsed_, (u32)iUsed_, (u32)idx.size(), (u32)v.size(), 0};
    for (auto& q : v) { m->box.add(q.pos); if (mats[(size_t)q.material()].flags & (MF_GLASS | MF_WATER)) m->blend = true; } m->center = m->box.center(); m->radius = length(m->box.ext());
    vb.update(vUsed_ * sizeof(Vertex), v.size() * sizeof(Vertex), v.data()); ib.update(iUsed_ * 4, idx.size() * 4, idx.data()); vUsed_ += v.size(); iUsed_ += idx.size();
    if (!name.empty()) byName_[name] = m->id; int id = m->id; meshes_.push_back(std::move(m)); return id;
}

// ---------- Materiales ----------
void MeshLib::uploadMats() {
    struct G { float tint[4]; float p[4]; float q[4]; }; std::vector<G> g(mats.size());
    for (size_t i = 0; i < mats.size(); i++) { auto& m = mats[i]; g[i] = {{m.tint.x, m.tint.y, m.tint.z, (float)m.layer}, {m.rough, m.metal, m.uvScale, m.normal}, {m.emissive, m.aux, 0, (float)m.wear}}; memcpy(&g[i].q[2], &m.flags, 4); }
    matBuf.create(g.size() * sizeof(G), g.data());
}
// En el paquete las texturas vienen en el formato propio de ondas (herramientas/compactar.py): color con tres canales, normales con dos (el tercero se recalcula) y mascaras con cada canal por su lado. En la carpeta de trabajo son JPEG.
static bool readTex(const std::string& base, std::vector<u8>& b) { const std::string p = fs::data(base + ".igf"); return fs::exists(p) ? fs::read(p, b) : fs::read(fs::data(base + ".jpg"), b); }
static bool decodeTex(const std::vector<u8>& b, Image& im) {
    if (b.size() < 16 || memcmp(b.data(), "IGFO", 4)) return !b.empty() && decodeImage(b.data(), b.size(), im, 4); Fotos F; if (!leeFotos(b, F)) return false; const size_t N = (size_t)F.n * F.n; const bool sueltos = F.canales == 1; const int C = minv(3, sueltos ? F.capas : F.canales);
    im.w = im.h = F.n; im.n = 4; im.px.assign(N * 4, 255); for (size_t i = 0; i < N; i++) { u8* d = &im.px[i * 4]; for (int c = 0; c < C; c++) d[c] = sueltos ? F.px[N * (size_t)c + i] : F.px[i * (size_t)F.canales + (size_t)c]; if (C == 2) { const float x = d[0] / 127.5f - 1, y = d[1] / 127.5f - 1; d[2] = (u8)std::lround(std::sqrt(maxv(0.f, 1 - x * x - y * y)) * 127.5f + 127.5f); } } return true;
}
// ---------- Relieve de las texturas ----------
// La altura de cada punto no viene en el paquete: sale de las normales, que son la pendiente. Se integran con una transformada de Fourier (Frankot y Chellappa), y como la textura se repite los bordes empalman solos.
static void fourier(std::complex<float>* a, int n, bool inv) {
    for (int i = 1, j = 0; i < n; i++) { int b = n >> 1; for (; j & b; b >>= 1) j ^= b; j ^= b; if (i < j) std::swap(a[i], a[j]); }
    for (int L = 2; L <= n; L <<= 1) { const double an = TAU / L * (inv ? 1 : -1); std::vector<std::complex<float>> w((size_t)L / 2); for (int k = 0; k < L / 2; k++) w[(size_t)k] = {(float)std::cos(an * k), (float)std::sin(an * k)};
        for (int i = 0; i < n; i += L) for (int k = 0; k < L / 2; k++) { const auto u = a[i + k], v = a[i + k + L / 2] * w[(size_t)k]; a[i + k] = u + v; a[i + k + L / 2] = u - v; } }
}
static void fourier2(std::vector<std::complex<float>>& a, int n, bool inv) { for (int v = 0; v < 2; v++) { for (int y = 0; y < n; y++) fourier(&a[(size_t)y * n], n, inv); for (int y = 0; y < n; y++) for (int x = 0; x < y; x++) std::swap(a[(size_t)y * n + x], a[(size_t)x * n + y]); } }
// D: alto total en lados de textura, altura media 0..1 y cuanta pendiente (varianza) se pierde al mirar desde lejos, niveles 2 a 7. px: normales con v = 0 abajo.
static void alturas(std::vector<u8> px, int n0, std::vector<u8>& h8, float* D) {
    constexpr int N = 512; int n = n0; double tot = -1; auto pend = [](const u8* q, float& a, float& b) { const float x = q[0] / 127.5f - 1, y = q[1] / 127.5f - 1, z = std::sqrt(maxv(.02f, 1 - x * x - y * y)); a = -x / z; b = -y / z; };
    std::vector<std::complex<float>> A; for (int m = 0; m < 8 && n >= 4; m++) { double s = 0; const size_t K = (size_t)n * n; if (n == N) A.resize(K); for (size_t i = 0; i < K; i++) { float a, b; pend(&px[i * 4], a, b); s += a * a + b * b; if (n == N) A[i] = {a, b}; } s /= 2. * (double)K; if (tot < 0) tot = s; if (m >= 2) D[m] = (float)maxv(0., tot - s); if (n > 4) { px = normalDownsample2(px.data(), n, n); n /= 2; } }
    fourier2(A, N, false); std::vector<std::complex<float>> H(A.size()); const std::complex<float> I(0, 1);
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { const auto z = A[(size_t)y * N + x], c = std::conj(A[(size_t)((N - y) % N) * N + (N - x) % N]), P = (z + c) * .5f, Q = (z - c) * std::complex<float>(0, -.5f); const float kx = (float)(x < N / 2 ? x : x - N), ky = (float)(y < N / 2 ? y : y - N); H[(size_t)y * N + x] = -I * (kx * P + ky * Q) / (float)(TAU * (kx * kx + ky * ky + 2.25)); }
    H[0] = 0; fourier2(H, N, true); std::vector<float> h(H.size()), o; for (size_t i = 0; i < h.size(); i++) h[i] = H[i].real() / (float)(N * N); o = h; const size_t a = h.size() / 200, b = h.size() - 1 - a; std::nth_element(o.begin(), o.begin() + (long)a, o.end()); const float lo = o[a]; std::nth_element(o.begin(), o.begin() + (long)b, o.end()); const float hi = maxv(o[b], lo + 1e-6f);
    D[0] = hi - lo; double me = 0; h8.resize(h.size()); for (size_t i = 0; i < h.size(); i++) { const float v = clampv((h[i] - lo) / (hi - lo), 0.f, 1.f); me += v; h8[i] = (u8)std::lround(v * 255); } D[1] = (float)(me / (double)h.size());
}
void MeshLib::cargaRelieve(const std::string& cdir) {
    constexpr int N = 512, NV = 8; const int n = (int)layers.size(); const bool R8 = gSoftGL; std::vector<std::vector<u8>> out((size_t)n); std::vector<float> D((size_t)n * 8, 0.f); size_t want = 32; for (int m = 0, w = N; m < NV; m++, w /= 2) want += R8 ? (size_t)w * w : (size_t)maxv(1, w / 4) * maxv(1, w / 4) * 8;
    Jobs::get().parallelFor(n, 1, [&](int a, int b) { for (int l = a; l < b; l++) {
        auto& o = out[(size_t)l]; float d[8] = {}; std::vector<u8> raw; readTex("texturas/mat/" + layers[(size_t)l] + "_n", raw); u64 hh = 1469598103934665603ull + (R8 ? 911 : 907); for (size_t i = 0; i < raw.size(); i += 7) { hh ^= raw[i]; hh *= 1099511628211ull; } const std::string cf = cdir.empty() ? "" : cdir + strf("%016llx.rel", (unsigned long long)hh); if (!cf.empty() && fs::read(cf, o) && o.size() == want) { memcpy(&D[(size_t)l * 8], o.data(), 32); continue; }
        Image im; std::vector<u8> h(N * N, 128); if (decodeTex(raw, im) && im.w == im.h && im.w >= N && (im.w & (im.w - 1)) == 0) { const size_t rb = (size_t)im.w * 4; for (int y = 0; y < im.h / 2; y++) std::swap_ranges(&im.px[(size_t)y * rb], &im.px[(size_t)y * rb] + rb, &im.px[(size_t)(im.h - 1 - y) * rb]); alturas(std::move(im.px), im.w, h, d); }
        o.resize(32); memcpy(o.data(), d, 32); for (int m = 0, w = N; m < NV; m++) { if (R8) o.insert(o.end(), h.begin(), h.end()); else { auto c = compressBC4(h.data(), w, w); o.insert(o.end(), c.begin(), c.end()); } if (m + 1 == NV) break; const int W = w / 2; std::vector<u8> q((size_t)W * W); for (int y = 0; y < W; y++) for (int x = 0; x < W; x++) q[(size_t)y * W + x] = (u8)((h[(size_t)y * 2 * w + x * 2] + h[(size_t)y * 2 * w + x * 2 + 1] + h[((size_t)y * 2 + 1) * w + x * 2] + h[((size_t)y * 2 + 1) * w + x * 2 + 1] + 2) / 4); h.swap(q); w = W; }
        memcpy(&D[(size_t)l * 8], d, 32); if (!cf.empty()) fs::writeAtomic(cf, o.data(), o.size()); } });
    const GLenum fm = R8 ? GL_R8 : GL_COMPRESSED_RED_RGTC1; tAlt.createArray(N, N, n, fm, NV); glPixelStorei(GL_UNPACK_ALIGNMENT, 1);
    for (int l = 0; l < n; l++) { size_t off = 32; for (int m = 0, w = N; m < NV; m++, w /= 2) { const size_t sz = R8 ? (size_t)w * w : (size_t)maxv(1, w / 4) * maxv(1, w / 4) * 8; if (R8) glTextureSubImage3D(tAlt.id, m, 0, 0, l, w, w, 1, GL_RED, GL_UNSIGNED_BYTE, &out[(size_t)l][off]); else glCompressedTextureSubImage3D(tAlt.id, m, 0, 0, l, w, w, 1, fm, (GLsizei)sz, &out[(size_t)l][off]); off += sz; } }
    capBuf.create(D.size() * 4, D.data());
}
void MeshLib::loadMaterials() {
    std::string s, err; Json j; if (!fs::readText(fs::data("materiales.json"), s) || !Json::parse(s, j, &err)) fatal("materiales.json: %s", err.c_str());
    layers.clear(); for (auto& l : j["capas"].arr()) layers.push_back(l.str());
    auto layerOf = [&](const std::string& n) { for (size_t i = 0; i < layers.size(); i++) if (layers[i] == n) return (int)i; LOGW("capa desconocida %s", n.c_str()); return 0; };
    static const std::pair<const char*, u32> F[] = {{"pintura", MF_PAINT}, {"vidrio", MF_GLASS}, {"follaje", MF_FOLIAGE}, {"recorte", MF_CUTOUT}, {"emisivo", MF_EMISSIVE}, {"doble", MF_TWOSIDED}, {"laca", MF_CLEARCOAT}, {"agua", MF_WATER}, {"tela", MF_FABRIC}, {"calco", MF_DECAL}, {"espuma", MF_FOAM}, {"patente", MF_PLATE}, {"piel", MF_SKIN}, {"banado", MF_FLOOD}, {"chorro", MF_JET}};
    for (auto& p : j["materiales"].items()) {
        const Json& m = p.second; Material a; a.name = p.first; a.layer = layerOf(m["capa"].str("liso")); if (m["color"].type() == Json::Str) a.tint = srgb((u32)strtoul(m["color"].str().c_str(), nullptr, 16));
        a.tint = a.tint * (float)m["brillo"].num(1); a.rough = (float)m["rug"].num(1); a.metal = (float)m["metal"].num(-1); a.uvScale = 1.f / (float)m["tam"].num(1); a.normal = (float)m["relieve"].num(1); a.emissive = (float)m["emision"].num(0); a.aux = (float)m["aux"].num(0); a.wear = m["vejez"].i(0);
        for (auto& f : m["marcas"].arr()) for (auto& q : F) if (f.str() == q.first) a.flags |= q.second; mats.push_back(a);
    }
    if (mats.size() > 4000) fatal("demasiados materiales (%zu)", mats.size());
    int n = (int)layers.size(), S = texSize, lv = Texture::mips(S) - 2;
    tAlb.createArray(S, S, n, GL_COMPRESSED_SRGB_S3TC_DXT1_EXT, lv); tNrm.createArray(S, S, n, GL_COMPRESSED_RG_RGTC2, lv); tOrm.createArray(S, S, n, GL_COMPRESSED_RGB_S3TC_DXT1_EXT, lv);
    for (Texture* t : {&tAlb, &tNrm, &tOrm}) t->aniso(8);
    std::vector<std::vector<u8>> out((size_t)n * 3); double t0 = nowSeconds(); std::string cdir = fs::userDir().empty() ? "" : fs::userDir() + "cache/"; if (!cdir.empty()) fs::makeDirs(cdir);
    size_t full = 0; for (int m = 0, w = S; m < lv; m++, w /= 2) full += (size_t)maxv(1, w / 4) * maxv(1, w / 4);
    std::atomic<int> made{0};
    Jobs::get().parallelFor(n * 3, 1, [&](int a, int b) {
        for (int k = a; k < b; k++) {
            int l = k / 3, c = k % 3; const char* suf[] = {"_c", "_n", "_m"}; std::vector<u8> raw; readTex("texturas/mat/" + layers[(size_t)l] + suf[c], raw); auto& o = out[(size_t)k]; size_t want = full * (c == 1 ? 16 : 8);
            u64 hh = 1469598103934665603ull + (u64)S * 31 + 5; for (size_t i = 0; i < raw.size(); i += 7) { hh ^= raw[i]; hh *= 1099511628211ull; } std::string cf = cdir.empty() ? "" : cdir + strf("%016llx.bc", (unsigned long long)hh); if (!cf.empty() && fs::read(cf, o) && o.size() == want) continue; o.clear(); made++;
            Image im; if (!decodeTex(raw, im)) { u8 d[3][4] = {{188, 188, 188, 255}, {128, 128, 255, 255}, {160, 0, 255, 255}}; im.w = im.h = 4; im.px.resize(64); for (int i = 0; i < 16; i++) memcpy(&im.px[(size_t)i * 4], d[c], 4); }
            else { size_t rb = (size_t)im.w * 4; std::vector<u8> t(rb); for (int y = 0; y < im.h / 2; y++) { u8 *p = &im.px[(size_t)y * rb], *q = &im.px[(size_t)(im.h - 1 - y) * rb]; memcpy(t.data(), p, rb); memcpy(p, q, rb); memcpy(q, t.data(), rb); } } // v = 0 abajo
            while (im.w > S) { im.px = c == 1 ? normalDownsample2(im.px.data(), im.w, im.h) : downsample2(im.px.data(), im.w, im.h, c == 0); im.w /= 2; im.h /= 2; }
            if (im.w < S) { std::vector<u8> q((size_t)S * S * 4); for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) memcpy(&q[((size_t)y * S + x) * 4], &im.px[((size_t)(y * im.h / S) * im.w + x * im.w / S) * 4], 4); im.px.swap(q); im.w = im.h = S; }
            int w = S; for (int m = 0; m < lv; m++) { auto bc = compressBC(im.px.data(), w, w, c == 1 ? 5 : 1); o.insert(o.end(), bc.begin(), bc.end()); if (m + 1 < lv) { im.px = c == 1 ? normalDownsample2(im.px.data(), w, w) : downsample2(im.px.data(), w, w, c == 0); w /= 2; } }
            if (!cf.empty()) fs::writeAtomic(cf, o.data(), o.size());
        }
    });
    for (int k = 0; k < n * 3; k++) { Texture* t = k % 3 == 0 ? &tAlb : k % 3 == 1 ? &tNrm : &tOrm; size_t off = 0; for (int m = 0, w = S; m < lv; m++) { size_t sz = (size_t)maxv(1, w / 4) * maxv(1, w / 4) * (k % 3 == 1 ? 16 : 8); glCompressedTextureSubImage3D(t->id, m, 0, 0, k / 3, w, w, 1, t->fmt, (GLsizei)sz, &out[(size_t)k][off]); off += sz; w = maxv(1, w / 2); } }
    if (made) LOGI("texturas comprimidas y guardadas en cache: %d", made.load());
    cargaRelieve(cdir);
    uploadMats(); LOGI("materiales: %zu en %d capas de %d px (%.1f s)", mats.size(), n, S, nowSeconds() - t0);
}

static void flipRows(Image& im) { size_t rb = (size_t)im.w * im.n; std::vector<u8> t(rb); for (int y = 0; y < im.h / 2; y++) { u8 *p = &im.px[(size_t)y * rb], *q = &im.px[(size_t)(im.h - 1 - y) * rb]; memcpy(t.data(), p, rb); memcpy(p, q, rb); memcpy(q, t.data(), rb); } }
void MeshLib::loadSkins() {
    std::string s; Json j; double t0 = nowSeconds(); designs.clear(); if (fs::readText(fs::data("disenos.json"), s) && Json::parse(s, j)) for (auto& d : j.arr()) { Design q; q.id = d["id"].str(); q.name[0] = d["n"][(size_t)0].str(); q.name[1] = d["n"][1].str(); std::string m = d["modo"].str(); q.mode = m == "rep" ? 1 : m == "base" ? 2 : m == "tope" ? 3 : 0; q.per = (float)d["per"].num(1); designs.push_back(q); }
    int n = maxv(1, (int)designs.size()), S = 512, lv = Texture::mips(S) - 2; tDes.createArray(S, S, n, GL_COMPRESSED_RG_RGTC2, lv); tDes.aniso(8); std::vector<std::vector<std::vector<u8>>> out((size_t)n);
    Jobs::get().parallelFor(n, 1, [&](int a, int b) { for (int i = a; i < b; i++) { Image im; if (i >= (int)designs.size() || !loadImage(fs::data("texturas/disenos/" + designs[(size_t)i].id + ".png"), im, 4) || im.w != S || im.h != S) { im.w = im.h = S; im.n = 4; im.px.assign((size_t)S * S * 4, 0); } flipRows(im); int w = S; for (int m = 0; m < lv; m++) { out[(size_t)i].push_back(compressBC(im.px.data(), w, w, 5)); if (m + 1 < lv) { im.px = downsample2(im.px.data(), w, w, false); w /= 2; } } } });
    for (int i = 0; i < n; i++) { int w = S; for (int m = 0; m < lv; m++) { auto& d = out[(size_t)i][(size_t)m]; glCompressedTextureSubImage3D(tDes.id, m, 0, 0, i, w, w, 1, tDes.fmt, (GLsizei)d.size(), d.data()); w /= 2; } }
    glTextureParameteri(tDes.id, GL_TEXTURE_WRAP_T, GL_REPEAT);
    std::string cdir = fs::userDir().empty() ? "" : fs::userDir() + "cache/"; if (!cdir.empty()) fs::makeDirs(cdir);
    auto load = [&](Texture& t, const char* f, int mode, GLenum fmt, bool srgb, bool rep) {
        std::vector<u8> raw, all; if (mode == 1) readTex(f, raw); else fs::read(fs::data(f), raw); u64 hh = 1469598103934665603ull + (u64)mode * 31 + 7; for (size_t i = 0; i < raw.size(); i += 7) { hh ^= raw[i]; hh *= 1099511628211ull; } std::string cf = cdir.empty() || raw.empty() ? "" : cdir + strf("%016llx.bct", (unsigned long long)hh);
        if (!cf.empty() && fs::read(cf, all) && all.size() > 16) { u32 h4[4]; memcpy(h4, all.data(), 16); int w = (int)h4[0], h = (int)h4[1], L = (int)h4[2]; size_t want = 16, bk = mode == 1 ? 8 : 16; for (int m = 0, x = w, y = h; m < L; m++, x = maxv(1, x / 2), y = maxv(1, y / 2)) want += (size_t)((x + 3) / 4) * ((y + 3) / 4) * bk; if (w > 0 && w <= 16384 && h > 0 && h <= 16384 && L > 0 && L < 16 && all.size() == want) { t.create2D(w, h, fmt, L); t.aniso(8); if (rep) t.wrap(GL_REPEAT); size_t off = 16; for (int m = 0; m < L; m++) { size_t sz = (size_t)((w + 3) / 4) * ((h + 3) / 4) * bk; glCompressedTextureSubImage2D(t.id, m, 0, 0, w, h, fmt, (GLsizei)sz, &all[off]); off += sz; w = maxv(1, w / 2); h = maxv(1, h / 2); } return; } }
        all.assign(16, 0); Image im; if (!decodeTex(raw, im)) { LOGE("falta %s", f); im.w = im.h = 4; im.n = 4; im.px.assign(64, 128); } flipRows(im); if (mode == 3) for (int it = 0; it < 6; it++) { // sangra el color hacia lo transparente para que no aparezcan bordes negros
            std::vector<u8> q = im.px; bool ch = false; for (int y = 0; y < im.h; y++) for (int x = 0; x < im.w; x++) { u8* p = &q[((size_t)y * im.w + x) * 4]; if (p[3] || (p[0] | p[1] | p[2])) continue; int r = 0, g = 0, b = 0, c = 0; for (int k = 0; k < 4; k++) { int X = x + (k == 0) - (k == 1), Y = y + (k == 2) - (k == 3); if (X < 0 || Y < 0 || X >= im.w || Y >= im.h) continue; const u8* o = &im.px[((size_t)Y * im.w + X) * 4]; if (o[3] || (o[0] | o[1] | o[2])) { r += o[0]; g += o[1]; b += o[2]; c++; } } if (c) { p[0] = (u8)maxv(1, r / c); p[1] = (u8)(g / c); p[2] = (u8)(b / c); ch = true; } } im.px.swap(q); if (!ch) break; }
        int L = Texture::mips(im.w) - 2, w = im.w, h = im.h; { u32 h4[4] = {(u32)w, (u32)h, (u32)maxv(1, L), 0}; memcpy(all.data(), h4, 16); } t.create2D(w, h, fmt, maxv(1, L)); t.aniso(8); if (rep) t.wrap(GL_REPEAT); for (int m = 0; m < maxv(1, L); m++) { auto d = compressBC(im.px.data(), w, h, mode); all.insert(all.end(), d.begin(), d.end()); glCompressedTextureSubImage2D(t.id, m, 0, 0, w, h, fmt, (GLsizei)d.size(), d.data()); if (m + 1 < L) { im.px = downsample2(im.px.data(), w, h, srgb); w = maxv(1, w / 2); h = maxv(1, h / 2); } } if (!cf.empty()) fs::writeAtomic(cf, all.data(), all.size()); };
    load(tDecal, "texturas/calcos.png", 3, GL_COMPRESSED_SRGB_ALPHA_S3TC_DXT5_EXT, true, false); load(tWearA, "texturas/desgaste_a", 1, GL_COMPRESSED_RGB_S3TC_DXT1_EXT, false, true); load(tWearB, "texturas/desgaste_b", 1, GL_COMPRESSED_RGB_S3TC_DXT1_EXT, false, true);
    LOGI("disenos: %zu, calcomanias %d px (%.1f s)", designs.size(), tDecal.w, nowSeconds() - t0);
}

} // namespace ig

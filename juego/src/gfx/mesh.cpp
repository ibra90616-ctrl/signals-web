#include "gfx/mesh.h"

namespace ig {

MeshLib& MeshLib::get() { static MeshLib m; return m; }

// Deshace delta + planos de bytes (ver blender/ignis_export.py).
static bool unpackStream(const u8*& p, const u8* end, std::vector<u8>& out, size_t count, size_t stride) {
    if (end - p < 4) return false; u32 cn; memcpy(&cn, p, 4); p += 4; if ((size_t)(end - p) < cn) return false;
    std::vector<u8> t(count * stride); if (!t.empty() && !inflateZlib(p, cn, t.data(), t.size())) return false; p += cn; out.resize(t.size());
    for (size_t s = 0; s < stride; s++) { u8 acc = 0; const u8* q = t.data() + s * count; for (size_t i = 0; i < count; i++) { acc = (u8)(acc + q[i]); out[i * stride + s] = acc; } }
    return true;
}
static vec3 jv3(const Json& j) { return {(float)j[(size_t)0].num(), (float)j[1].num(), (float)j[2].num()}; }

bool MeshLib::loadPack(const std::string& file) {
    std::vector<u8> b; std::string path = fs::data("modelos/" + file);
    if (!fs::read(path, b) || b.size() < 16 || memcmp(b.data(), "IGMP", 4)) { LOGW("paquete de modelos no disponible: %s", file.c_str()); return false; }
    u32 ver, jl, jc; memcpy(&ver, &b[4], 4); memcpy(&jl, &b[8], 4); memcpy(&jc, &b[12], 4);
    std::string js(jl, 0); if (!inflateZlib(&b[16], jc, (u8*)js.data(), jl)) { LOGE("%s: cabecera danada", file.c_str()); return false; }
    Json root; std::string err; if (!Json::parse(js, root, &err)) { LOGE("%s: %s", file.c_str(), err.c_str()); return false; }
    // Traduccion de materiales por nombre
    std::vector<int> mm; for (auto& m : root["materiales"].arr()) { int id = matId(m.str()); if (id < 0) { LOGW("%s: material desconocido '%s'", file.c_str(), m.str().c_str()); id = 0; } mm.push_back(id); }
    const u8* p = &b[16 + jc]; const u8* end = b.data() + b.size(); size_t v0 = v_.size();
    for (auto& jm : root["mallas"].arr()) {
        auto m = std::make_unique<Mesh>(); m->name = jm["n"].str(); m->baseLen = (float)jm["largo"].num(); m->extra = jm["x"];
        for (auto& l : jm["lod"].arr()) {
            u32 nv = (u32)l["v"].num(), ni = (u32)l["i"].num(); std::vector<u8> vb8, ib8;
            if (!unpackStream(p, end, vb8, nv, sizeof(Vertex)) || !unpackStream(p, end, ib8, ni, 4)) { LOGE("%s: malla danada %s", file.c_str(), m->name.c_str()); return false; }
            if (m->lods >= 4) continue;
            MeshLod& L = m->lod[m->lods++]; L.baseVertex = (u32)v_.size(); L.firstIndex = (u32)i_.size(); L.count = ni; L.verts = nv; L.err = (float)l["e"].num();
            size_t a = v_.size(); v_.resize(a + nv); memcpy((void*)&v_[a], vb8.data(), vb8.size()); size_t c = i_.size(); i_.resize(c + ni); memcpy(&i_[c], ib8.data(), ib8.size());
            for (size_t k = a; k < v_.size(); k++) { Vertex& q = v_[k]; q.mat = (u8)(q.mat < mm.size() ? mm[q.mat] : 0); if (m->lods == 1) m->box.add(q.pos); if (mats[q.mat].flags & MF_GLASS) m->blend = true; }
        }
        m->center = m->box.center(); m->radius = length(m->box.ext());
        for (auto& s : jm["enganches"].arr()) { Socket k; k.name = s["n"].str(); k.pos = jv3(s["p"]); auto& r = s["r"]; if (r.size() == 4) k.rot = quat((float)r[(size_t)0].num(), (float)r[1].num(), (float)r[2].num(), (float)r[3].num()); k.size = (float)s["s"].num(); m->sockets.push_back(k); }
        for (auto& h : jm["casco"].arr()) m->hull.push_back(jv3(h));
        for (auto& h : jm["cajas"].arr()) { AABB a; a.lo = jv3(h[(size_t)0]); a.hi = jv3(h[1]); m->boxes.push_back(a); }
        // Triangulos de CPU para fragmentar: LOD mas ligero que tenga suficientes caras
        int fl = m->lods - 1; while (fl > 0 && m->lod[fl].count < 900) fl--;
        const MeshLod& F = m->lod[maxv(fl, 0)]; if (m->lods && F.count < 60000) { m->tris.reserve(F.count); for (u32 k = 0; k < F.count; k++) m->tris.push_back(v_[F.baseVertex + i_[F.firstIndex + k]].pos); }
        m->id = (int)meshes_.size(); if (byName_.count(m->name)) LOGW("modelo repetido: %s", m->name.c_str()); byName_[m->name] = m->id; meshes_.push_back(std::move(m));
    }
    LOGI("modelos %s: %zu mallas, %.2f M vertices", file.c_str(), root["mallas"].size(), (double)(v_.size() - v0) / 1e6); return true;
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
void MeshLib::finish() {
    vUsed_ = v_.size(); iUsed_ = i_.size(); vCap_ = vUsed_ + 400000; iCap_ = iUsed_ + 1200000;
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
    for (auto& q : v) { m->box.add(q.pos); if (mats[q.mat].flags & MF_GLASS) m->blend = true; } m->center = m->box.center(); m->radius = length(m->box.ext());
    vb.update(vUsed_ * sizeof(Vertex), v.size() * sizeof(Vertex), v.data()); ib.update(iUsed_ * 4, idx.size() * 4, idx.data()); vUsed_ += v.size(); iUsed_ += idx.size();
    if (!name.empty()) byName_[name] = m->id; int id = m->id; meshes_.push_back(std::move(m)); return id;
}

// ---------- Materiales ----------
void MeshLib::uploadMats() {
    struct G { float tint[4]; float p[4]; float q[4]; }; std::vector<G> g(mats.size());
    for (size_t i = 0; i < mats.size(); i++) { auto& m = mats[i]; g[i] = {{m.tint.x, m.tint.y, m.tint.z, (float)m.layer}, {m.rough, m.metal, m.uvScale, m.normal}, {m.emissive, m.aux, 0, 0}}; memcpy(&g[i].q[2], &m.flags, 4); }
    matBuf.create(g.size() * sizeof(G), g.data());
}
void MeshLib::loadMaterials() {
    std::string s, err; Json j; if (!fs::readText(fs::data("materiales.json"), s) || !Json::parse(s, j, &err)) fatal("materiales.json: %s", err.c_str());
    layers.clear(); for (auto& l : j["capas"].arr()) layers.push_back(l.str());
    auto layerOf = [&](const std::string& n) { for (size_t i = 0; i < layers.size(); i++) if (layers[i] == n) return (int)i; LOGW("capa desconocida %s", n.c_str()); return 0; };
    static const std::pair<const char*, u32> F[] = {{"pintura", MF_PAINT}, {"vidrio", MF_GLASS}, {"follaje", MF_FOLIAGE}, {"recorte", MF_CUTOUT}, {"emisivo", MF_EMISSIVE}, {"doble", MF_TWOSIDED}, {"laca", MF_CLEARCOAT}, {"agua", MF_WATER}, {"tela", MF_FABRIC}};
    for (auto& p : j["materiales"].items()) {
        const Json& m = p.second; Material a; a.name = p.first; a.layer = layerOf(m["capa"].str("liso")); if (m["color"].type() == Json::Str) a.tint = srgb((u32)strtoul(m["color"].str().c_str(), nullptr, 16));
        a.tint = a.tint * (float)m["brillo"].num(1); a.rough = (float)m["rug"].num(1); a.metal = (float)m["metal"].num(-1); a.uvScale = 1.f / (float)m["tam"].num(1); a.normal = (float)m["relieve"].num(1); a.emissive = (float)m["emision"].num(0); a.aux = (float)m["aux"].num(0);
        for (auto& f : m["marcas"].arr()) for (auto& q : F) if (f.str() == q.first) a.flags |= q.second; mats.push_back(a);
    }
    if (mats.size() > 255) fatal("demasiados materiales (%zu)", mats.size());
    int n = (int)layers.size(), S = texSize, lv = Texture::mips(S) - 2;
    tAlb.createArray(S, S, n, GL_COMPRESSED_SRGB_S3TC_DXT1_EXT, lv); tNrm.createArray(S, S, n, GL_COMPRESSED_RG_RGTC2, lv); tOrm.createArray(S, S, n, GL_COMPRESSED_RGB_S3TC_DXT1_EXT, lv);
    for (Texture* t : {&tAlb, &tNrm, &tOrm}) t->aniso(8);
    struct Out { std::vector<std::vector<u8>> mip; }; std::vector<Out> out((size_t)n * 3); double t0 = nowSeconds();
    Jobs::get().parallelFor(n * 3, 1, [&](int a, int b) {
        for (int k = a; k < b; k++) {
            int l = k / 3, c = k % 3; const char* suf[] = {"_c.jpg", "_n.jpg", "_m.jpg"}; Image im; std::string f = fs::data("texturas/mat/" + layers[(size_t)l] + suf[c]);
            if (!loadImage(f, im, 4)) { u8 d[3][4] = {{188, 188, 188, 255}, {128, 128, 255, 255}, {160, 0, 255, 255}}; im.w = im.h = 4; im.px.resize(64); for (int i = 0; i < 16; i++) memcpy(&im.px[(size_t)i * 4], d[c], 4); }
            while (im.w > S) { im.px = c == 1 ? normalDownsample2(im.px.data(), im.w, im.h) : downsample2(im.px.data(), im.w, im.h, c == 0); im.w /= 2; im.h /= 2; }
            if (im.w < S) { std::vector<u8> q((size_t)S * S * 4); for (int y = 0; y < S; y++) for (int x = 0; x < S; x++) memcpy(&q[((size_t)y * S + x) * 4], &im.px[((size_t)(y * im.h / S) * im.w + x * im.w / S) * 4], 4); im.px.swap(q); im.w = im.h = S; }
            int w = S; for (int m = 0; m < lv; m++) { out[(size_t)k].mip.push_back(compressBC(im.px.data(), w, w, c == 1 ? 5 : 1)); if (m + 1 < lv) { im.px = c == 1 ? normalDownsample2(im.px.data(), w, w) : downsample2(im.px.data(), w, w, c == 0); w /= 2; } }
        }
    });
    for (int k = 0; k < n * 3; k++) { Texture* t = k % 3 == 0 ? &tAlb : k % 3 == 1 ? &tNrm : &tOrm; int w = S; for (int m = 0; m < lv; m++) { auto& d = out[(size_t)k].mip[(size_t)m]; glCompressedTextureSubImage3D(t->id, m, 0, 0, k / 3, w, w, 1, t->fmt, (GLsizei)d.size(), d.data()); w = maxv(1, w / 2); } }
    uploadMats(); LOGI("materiales: %zu en %d capas de %d px (%.1f s)", mats.size(), n, S, nowSeconds() - t0);
}

} // namespace ig

// Lo chiquito que le da vida a la calle: luces de autos y faroles vistas de lejos, giros y balizas, banderas, guirnaldas y pajaros.
#include "gfx/calleview.h"
#include "gfx/render.h"
#include "sim/mundo.h"
#include "sim/world.h"

namespace ig {

static inline float h01(u32 h, int k) { return (float)(hash3((int)h, k, 77, 3) & 0xffff) / 65535.f; }
static u32 oct(const vec3& n0) { vec3 n = n0 * (1 / maxv(1e-6f, std::fabs(n0.x) + std::fabs(n0.y) + std::fabs(n0.z))); vec2 e(n.x, n.y); if (n.z < 0) e = vec2((1 - std::fabs(n.y)) * (n.x >= 0 ? 1.f : -1.f), (1 - std::fabs(n.x)) * (n.y >= 0 ? 1.f : -1.f)); auto q = [](float v) { return (u32)(u16)(i16)std::lround(clampv(v, -1.f, 1.f) * 32767); }; return q(e.x) | q(e.y) << 16; }
static u32 cono(float minimo, float c0, float c1) { auto q = [](float v) { return (u32)(u8)(i8)std::lround(clampv(v, -1.f, 1.f) * 127); }; return q(minimo) | q(c0) << 8 | q(c1) << 16; }
static constexpr u32 TODO = 0x810000; // cono: alumbra parejo para todos lados
static u32 tono(const vec3& c, int modo = 0, float fase = 0) { auto q = [](float v) { return (u32)clampv((int)std::lround(std::sqrt(maxv(v, 0.f)) * 255), 0, 255); }; return q(c.x) | q(c.y) << 8 | q(c.z) << 16 | (u32)modo << 29 | ((u32)(fase * 32) & 31) << 24; }
static u32 bits(float f) { u32 u; memcpy(&u, &f, 4); return u; }
static const vec3 BLANCO(1.f, .93f, .82f), ROJO(1.f, .035f, .015f), AMBAR(1.f, .36f, .02f), AZUL(.03f, .12f, 1.f);

CalleView::~CalleView() { for (auto& t : tl_) t.second.lu.destroy(); }
void CalleView::fijas(Tl& l) { // faroles y balizas de los edificios altos: una sola vez por tesela
    if (l.nl >= 0) return; const Tesela& t = *l.t; auto& M = MeshLib::get(); std::vector<Luz> v; const double R = body(EARTH).radius; const vec3 up(normalize(t.o)); vec3 cab[3]; const u8 T[3] = {C_FAROL, C_FAROLB, C_FAROLP}; for (int k = 0; k < 3; k++) { cab[k] = vec3(0, 0, k == 2 ? 3.6f : 8.3f); if (mCo_[T[k]][0] >= 0) if (const Socket* s = M.at(mCo_[T[k]][0]).socket("luz")) cab[k] = s->pos; }
    for (size_t i = 0; i < l.ob.size(); i++) { const Ob& o = l.ob[i]; const int k = o.tipo == C_FAROL ? 0 : o.tipo == C_FAROLB ? 1 : o.tipo == C_FAROLP ? 2 : -1; if (k < 0) continue; const u32 se = hash3((int)i, t.x, t.y, 17); const bool calida = h01(se, 5) < .35f; const vec3 p(o.p - t.o + dvec3(o.q * cab[k])); v.push_back({vec4(p, k == 2 ? .16f : .14f), vec4(0, 0, 0, 0), tono(calida ? vec3(1.f, .60f, .26f) : vec3(1.f, .86f, .68f)), bits(k == 2 ? .30f : 1.9f), oct(up * -1.f), k == 2 ? TODO : cono(.09f, -.05f, .75f)}); }
    for (auto& e : t.ed) { const float H = e.alto - e.base; if (H < 48 || (H < 90 && (hash3((int)(e.c.x * 3), (int)(e.c.y * 3), t.x, 5) & 3))) continue; const dvec3 p = t.dir(e.c.x, e.c.y) * (R + e.alto + 1.6) - t.o; const float f = h01(hash3((int)e.c.x, (int)e.c.y, t.y, 6), 1); v.push_back({vec4(vec3(p), .16f), vec4(0, 0, 0, 0), tono(ROJO, H > 110 ? 2 : 0, f), bits(H > 110 ? 1.4f : .10f), 0, TODO}); }
    l.nl = (int)v.size(); if (l.nl) l.lu.create(v.size() * sizeof(Luz), v.data());
}
void CalleView::luces(const FrameDesc& f, const Vida& v, bool noche) {
    lu_.clear(); noche_ = noche; const dvec3 cam = f.view.pos; const float rm = noche ? 2600.f : 260.f;
    auto pon = [&](const vec3& p, float r, const vec3& vel, u32 col, float I, const vec3& dir, u32 co) { lu_.push_back({vec4(p, r), vec4(vel, 0), col, bits(I), co == TODO ? 0u : oct(dir), co}); };
    for (auto& a : v.autos()) {
        const vec3 o(a.pos - cam); const float d = length(o); if (d > rm) continue; const AutoD& D = autoD(a.tipo); const vec3 z = normalize(cross(a.ade, a.arr)), vel = a.ade * a.v; const float an = D.ancho * .5f - (D.ancho > 1.2f ? .24f : D.ancho * .5f), fr = D.eje * .5f + D.adel, tr = D.eje * .5f - D.eje + -(D.largo - D.eje - D.adel) + D.eje * .5f - D.eje * .5f, alt = D.alto > 2.4f ? .85f : D.ancho < 1 ? .85f : .68f; const int nl = an > .1f ? 2 : 1; const u32 co = cono(.02f, .05f, .96f), cr = cono(.04f, -.15f, .85f);
        for (int k = 0; k < nl; k++) { const float x = nl == 1 ? 0.f : k ? an : -an; const vec3 A = o + a.ade * fr + z * x + a.arr * alt, B = o + a.ade * tr + z * x + a.arr * (alt + .16f);
            if (noche && a.luces & AL_FAROS && d > 14) { pon(A, .075f, vel, tono(BLANCO), 1.5f, a.ade, co); pon(B, .07f, vel, tono(ROJO), .016f, a.ade * -1.f, cr); } if (a.luces & AL_FRENO && d > 24) pon(B, .075f, vel, tono(ROJO), .11f, a.ade * -1.f, cr);
            const bool gira = nl == 1 ? a.luces & (AL_IZQ | AL_DER) : a.luces & (k ? AL_DER : AL_IZQ); if (gira) { const float fa = h01(a.sem, 50); pon(A + z * (x * .16f), .045f, vel, tono(AMBAR, 1, fa), .22f, normalize(a.ade + z * (k ? .5f : -.5f)), cono(.05f, -.3f, .7f)); pon(B + z * (x * .12f), .045f, vel, tono(AMBAR, 1, fa), .16f, normalize(z * (k ? .5f : -.5f) - a.ade), cono(.05f, -.3f, .7f)); } }
        if (a.luces & AL_BALIZA) for (int k = 0; k < 4; k++) { const float x = ((float)k - 1.5f) * .26f; const bool pol = a.tipo == A_PATRULLA; pon(o - a.ade * .12f + z * x + a.arr * (D.alto + .10f), .06f, vel, tono(pol && k > 1 ? AZUL : ROJO, 3, k > 1 ? .5f : 0.f), .9f, a.arr, TODO); }
    }
    if (!lu_.empty()) lb_.stream(lu_.data(), lu_.size() * sizeof(Luz)); nLuces = (int)lu_.size();
}

// ---------- Telas ----------
void CalleView::telas(const FrameDesc& f, const Vista& w, const dvec2& cm) {
    te_.clear(); gu_.clear(); const dvec3 cam = f.view.pos, up = normalize(cam); const double R = body(EARTH).radius; vec3 vi(f.wind); vi = vi - vec3(up) * dot(vi, vec3(up)); if (length(vi) < .6f) { const dmat3 E = enuBasis(up); vi = vec3(E.c[0] * .9 + E.c[1] * .5); } const float rb = 420 * maxv(.6f, detalle), rg = 150 * maxv(.6f, detalle); static const char* OTRAS[14] = {"US", "GB", "FR", "DE", "JP", "ES", "IT", "BR", "CA", "MX", "AR", "KR", "SV", "AU"};
    for (auto& t : w.t) { if (!t || t->band.empty()) continue; const dvec2 c = t->local(cm); if (c.x < -rb || c.y < -rb || c.x > t->S + rb || c.y > t->S + rb) continue; const int propia = regionId(t->dir(t->S * .5, t->S * .5));
        for (auto& b : t->band) { const float dx = b.a.x - (float)c.x, dy = b.a.y - (float)c.y, r = b.h > 0 ? rb : rg; if (dx * dx + dy * dy > r * r) continue; auto en = [&](const vec3& p) { return vec3(t->dir(p.x, p.y) * (R + p.z) - cam); }; const vec3 A = en(b.a), B = en(b.b); const float az = (float)(b.dat >> 8 & 0xffff) / 65536.f; const vec4 k(vi * (.7f + .6f * h01(b.dat, 3)), az);
            if (b.h > 0) { int cual = propia; if (b.dat & 255) cual = codigo(OTRAS[(b.dat >> 12) % 14]); te_.push_back({vec4(A, b.h), vec4(B, (float)maxv(0, cual) + .25f), k}); } else { gu_.push_back({vec4(A, .03f * length(B - A)), vec4(B, 0), k}); ca_.push_back({vec4(A, .03f * length(B - A)), vec4(B, .007f)}); } } }
    if (!te_.empty()) tb_.stream(te_.data(), te_.size() * sizeof(Tela)); if (!gu_.empty()) gb_.stream(gu_.data(), gu_.size() * sizeof(Tela)); nTelas = (int)(te_.size() + gu_.size());
}
int CalleView::codigo(const char* c) { for (int i = 0; i < 260; i++) { const Region& r = region(i); if (r.pais[0] == c[0] && r.pais[1] == c[1]) return i; } return 0; }
void CalleView::cargaBanderas() { // una capa por pais, en el orden de datos/mundo/paises.json
    if (tBan_.id) return; const int W = 128, H = 88, COL = 16, LV = 4; Image im; if (!loadImage(fs::data("mundo/banderas.png"), im, 4) || im.w != W * COL) { LOGW("falta banderas.png"); im.w = W * COL; im.h = H; im.px.assign((size_t)im.w * im.h * 4, 200); } const int n = COL * (im.h / H); tBan_.createArray(W, H, n, GL_COMPRESSED_SRGB_S3TC_DXT1_EXT, LV); tBan_.aniso(8); tBan_.wrap(GL_CLAMP_TO_EDGE); std::vector<std::vector<u8>> o((size_t)n * LV);
    Jobs::get().parallelFor(n, 4, [&](int a, int b) { for (int i = a; i < b; i++) { std::vector<u8> q((size_t)W * H * 4); for (int y = 0; y < H; y++) memcpy(&q[(size_t)y * W * 4], &im.px[((size_t)(i / COL * H + y) * im.w + (size_t)(i % COL) * W) * 4], (size_t)W * 4); for (int m = 0, w = W, h = H; m < LV; m++) { o[(size_t)i * LV + (size_t)m] = compressBC(q.data(), w, h, 1); if (m + 1 < LV) { q = downsample2(q.data(), w, h, true); w /= 2; h /= 2; } } } });
    for (int i = 0; i < n; i++) for (int m = 0, w = W, h = H; m < LV; m++, w /= 2, h /= 2) { auto& d = o[(size_t)i * LV + (size_t)m]; glCompressedTextureSubImage3D(tBan_.id, m, 0, 0, i, w, h, 1, tBan_.fmt, (GLsizei)d.size(), d.data()); }
}

// ---------- Pajaros ----------
void CalleView::aves(const FrameDesc& f, const Vida& v) {
    av_.clear(); const Mundo& M = Mundo::get(); const dvec3 cam = f.view.pos, up = normalize(cam); const double R = body(EARTH).radius; const float dt = minv((float)f.dt, .1f); const dmat3 E = enuBasis(up); for (int i = 0; i < 3; i++) ej_[i] = vec4(vec3(E.c[i]), 0); const dvec2 m = merc::of(up); const double kc = 170 / merc::metros(m.y, R); const int cx = (int)std::floor(m.x / kc), cy = (int)std::floor(m.y / kc); const double alt = length(cam) - R; const bool luz = dot(normalize(f.sun), up) > -.04;
    const Region G = regionDe(up); for (auto it = ba_.begin(); it != ba_.end();) { const int x = (int)(it->first >> 32), y = (int)(u32)it->first; it = std::abs(x - cx) > 3 || std::abs(y - cy) > 3 || !luz ? ba_.erase(it) : std::next(it); } if (!luz) { nAves = 0; return; }
    int nuevas = 0; for (int j = -2; j <= 2 && nuevas < 2; j++) for (int i = -2; i <= 2 && nuevas < 2; i++) {
        const u64 k = (u64)(u32)(cx + i) << 32 | (u32)(cy + j); if (ba_.count(k)) continue; const u32 h = hash3(cx + i, cy + j, 9, 4); const dvec3 c0 = merc::dir((cx + i + .5) * kc, (cy + j + .5) * kc); double hs, kk, su; if (!M.tesela(c0, hs, kk, su)) continue; nuevas++; Bandada b; CubreM cu; M.cubre(c0, cu); const bool ciudad = cu.ciudad > .4f; b.vuela = -1; const float r = h01(h, 1);
        if (r > (ciudad ? .80f : .45f)) { ba_[k] = b; continue; } b.suelo = ciudad ? r < .55f : r < .12f; b.tipo = b.suelo ? (G.estilo == 0 || G.estilo == 6 || G.estilo == 8 ? (h01(h, 2) < .35f ? 2 : 0) : 0) : h01(h, 2) < .55f ? 0 : h01(h, 2) < .8f ? 2 : 1; b.c = c0;
        if (b.suelo) { bool ok = false; for (int q = 0; q < 14 && !ok; q++) { const dvec3 d = merc::dir((cx + i + h01(h, 20 + q)) * kc, (cy + j + h01(h, 40 + q)) * kc); const SueloM s = M.suelo(d); CubreM z; if (s.camino || !M.cubre(d, z) || M.techo(d) > -1e8 || z.agua > -2 || (!s.vereda && z.cesped < .4f && z.centro < .3f && z.pavimento < .5f)) continue; b.c = d; ok = true; } if (!ok) { b.suelo = false; } }
        if (!M.tesela(b.c, hs, kk, su)) continue; b.alt = b.suelo ? hs : hs + 26 + 40 * h01(h, 3); b.r = b.suelo ? 1.6 + 3 * h01(h, 4) : 14 + 34 * h01(h, 4); const int n = b.suelo ? 5 + (int)(h01(h, 5) * 15) : 6 + (int)(h01(h, 5) * 18); for (int q = 0; q < n; q++) { Ave1 a; const u32 s = hash3((int)h, q, 3, 8); const float an = (float)TAU * h01(s, 1), ra = (float)b.r * std::sqrt(h01(s, 2)); a.p = vec2(std::cos(an), std::sin(an)) * ra; a.yaw = (float)TAU * h01(s, 3); a.sem = s; a.t = 3 * h01(s, 4); a.fase = 9 * h01(s, 5); b.a.push_back(a); } ba_[k] = std::move(b); }
    static const u32 CU[3][4] = {{0x7d8790, 0x4a5560, 0x9aa3aa, 0x3a4046}, {0xf2f2ee, 0xf6f6f2, 0xb9bfc4, 0x2a2c2e}, {0x17161c, 0x1d1a26, 0x121217, 0x0c0c10}}; const auto& au = v.autos();
    for (auto& kv : ba_) { Bandada& b = kv.second; if (b.a.empty()) continue; const dvec3 c = b.c * (R + b.alt); const vec3 o(c - cam); const float d = length(o); if (d > 420) continue; if (b.vuela >= 0) { b.vuela += dt; if (b.vuela > 26) b.vuela = -1; } else if (b.suelo && d < 130) { bool sus = d < 4.5f && alt < b.alt + 4; for (size_t i = 0; i < au.size() && !sus; i++) if (au[i].v > 1.5f && length2(au[i].pos - c) < 30) sus = true; if (sus) b.vuela = 0; }
        const float giro = (hash3((int)(kv.first >> 32), (int)kv.first, 1, 1) & 1) ? 1.f : -1.f; const vec3 e0 = ej_[0].xyz(), e1 = ej_[1].xyz(), e2 = ej_[2].xyz(); const float tam = b.tipo == 1 ? 1.5f : b.tipo == 2 ? 1.12f : 1.f;
        for (auto& a : b.a) { vec3 p; float yaw = a.yaw, pit = 0, rol = 0, al = 0, ab = 0; vec3 ve(0.f); a.fase += dt;
            const float sale = b.suelo ? b.vuela - .5f * h01(a.sem, 6) : 100.f; const float k = !b.suelo ? 1.f : b.vuela < 0 ? 0.f : (float)(smoothstep(0.f, 3.5f, sale) * (1 - smoothstep(21.f, 25.f, b.vuela)));
            if (k > 0) { const float rv = b.suelo ? 11 + 5 * h01(a.sem, 7) : (float)b.r * (.75f + .4f * h01(a.sem, 7)), w = 9.5f / rv, an = giro * (w * (float)std::fmod(f.time, 4000.) * (b.suelo ? 1.f : 1.f)) + 1.5f * h01(a.sem, 8), hz = (b.suelo ? 9.f + 5 * h01(a.sem, 9) : 5 * h01(a.sem, 9)) + 1.2f * std::sin(a.fase * .7f); const vec2 q(std::cos(an) * rv, std::sin(an) * rv); const vec2 tg = vec2(-q.y, q.x) * (giro / rv); p = vec3(q.x, q.y, hz); yaw = std::atan2(tg.y, tg.x); rol = -giro * .32f; ve = (e0 * tg.x + e1 * tg.y) * 9.5f; const bool planea = b.suelo ? false : std::sin(a.fase * .55f + 6 * h01(a.sem, 10)) > .35f; al = planea ? .12f : .15f + .75f * std::sin(a.fase * (b.tipo == 1 ? 17.f : 34.f)); ab = 1; if (k < 1) { const vec3 g(a.p.x, a.p.y, 0); const vec3 z = p; p = g + (z - g) * k; const vec2 dd(z.x - g.x, z.y - g.y); yaw = std::atan2(dd.y, dd.x); if (b.vuela > 15) yaw += PIf; rol = 0; pit = b.vuela > 15 ? .1f : .5f; al = .15f + .95f * std::sin(a.fase * 42); ve = (e0 * dd.x + e1 * dd.y) * .3f; ab = minv(1.f, k * 30); } }
            else { a.t -= dt; if (a.t < 0) { a.est = (u8)(h01(a.sem, 60 + (int)(a.fase * 7)) * 3); a.t = a.est == 1 ? .8f + 2 * h01(a.sem, 90 + (int)(a.fase * 3)) : .6f + 1.8f * h01(a.sem, 90 + (int)(a.fase * 3)); if (a.est == 1) { a.yaw += 2.4f * (h01(a.sem, 30 + (int)(a.fase * 5)) - .5f); if (length(a.p) > b.r) a.yaw = std::atan2(-a.p.y, -a.p.x); } } if (a.est == 1) a.p = a.p + vec2(std::cos(a.yaw), std::sin(a.yaw)) * (.28f * dt); yaw = a.yaw; p = vec3(a.p.x, a.p.y, .085f * tam); pit = a.est == 2 ? -.55f - .35f * std::fabs(std::sin(a.fase * 7)) : a.est == 1 ? .06f * std::sin(a.fase * 16) : .12f; }
            const float g = .8f + .45f * h01(a.sem, 12); const u32* cu = CU[b.tipo]; u32 cc[4] = {cu[0], cu[1], cu[2], cu[3]}; if (b.tipo == 0 && h01(a.sem, 13) < .14f) { const u32 o2 = h01(a.sem, 14) < .5f ? 0xe8e4de : 0x6a4a3a; for (auto& x : cc) x = o2; } auto ten = [&](u32 x) { auto s = [&](int q) { return (u32)clampv((int)((float)(x >> q & 255) * g), 0, 255); }; return s(16) | s(8) << 8 | s(0) << 16 | 255u << 24; };
            av_.push_back({vec4(o + e0 * p.x + e1 * p.y + e2 * p.z, yaw), {pit, rol, al, tam * (.92f + .16f * h01(a.sem, 15))}, vec4(ve, ab), {ten(cc[0]), ten(cc[1]), ten(cc[2]), ten(cc[3])}}); } }
    if (!av_.empty()) vb_.stream(av_.data(), av_.size() * sizeof(Ave)); nAves = (int)av_.size();
}

void CalleView::dibujaMenudo(double pxK) const {
    auto& L = ShaderLib::get(); const float px = (float)(1 / pxK);
    if (!te_.empty() && tBan_.id) { Shader& s = L.gfx("bandera.vs.glsl", "bandera.fs.glsl"); s.use(); s.set("uPx", px); tBan_.bind(0); tb_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glBindVertexArray(gEmptyVao); glDrawArraysInstanced(GL_TRIANGLES, 0, 36 + 14 * 7 * 6, (GLsizei)te_.size()); }
    if (!gu_.empty()) { static const vec4 CO[8] = {vec4(srgb(0xe23b3b), 1), vec4(srgb(0xf4c021), 1), vec4(srgb(0x2f9e52), 1), vec4(srgb(0x2d6fd0), 1), vec4(srgb(0xf08024), 1), vec4(srgb(0xd94aa0), 1), vec4(srgb(0xf2f0ea), 1), vec4(srgb(0x33b5b0), 1)}; Shader& s = L.gfx("bandera.vs.glsl", "bandera.fs.glsl", "GUIRNALDA=1"); s.use(); s.set("uCol", CO, 8); gb_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glBindVertexArray(gEmptyVao); glDrawArraysInstanced(GL_TRIANGLES, 0, 28 * 6, (GLsizei)gu_.size()); }
    if (!av_.empty()) { Shader& s = L.gfx("ave.vs.glsl", "ave.fs.glsl"); s.use(); s.set("uEj", ej_, 3); vb_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glBindVertexArray(gEmptyVao); glDrawArraysInstanced(GL_TRIANGLES, 0, 78, (GLsizei)av_.size()); }
    { Shader& s = L.gfx("destello.vs.glsl", "destello.fs.glsl"); s.use(); glBindVertexArray(gEmptyVao); if (!lu_.empty()) { s.set("uOrg", vec4(0, 0, 0, px)); lb_.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glDrawArraysInstanced(GL_TRIANGLES, 0, 6, (GLsizei)lu_.size()); } if (noche_) for (auto& t : tl_) if (t.second.nl > 0) { s.set("uOrg", vec4(vec3(t.second.t->o - cam_), px)); t.second.lu.bindBase(GL_SHADER_STORAGE_BUFFER, 0); glDrawArraysInstanced(GL_TRIANGLES, 0, 6, t.second.nl); } }
}

} // namespace ig

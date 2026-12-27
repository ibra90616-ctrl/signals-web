#include "gfx/patentes.h"
#include "sim/body.h"
#include "sim/mundo.h"
#include "stb/stb_truetype.h"

namespace ig {

static float az(u32 s, int k) { return (float)hash01(hash3((int)s, k, 71, 0x9a7e)); }
static u32 sigue(const std::string& s, size_t& i) { const u8 c = (u8)s[i++]; if (c < 0x80) return c; int n = c >= 0xf0 ? 3 : c >= 0xe0 ? 2 : 1; u32 v = c & (0x3f >> n); while (n-- && i < s.size()) v = v << 6 | ((u8)s[i++] & 0x3f); return v; }
static std::vector<std::string> trozos(const std::string& s) { std::vector<std::string> v; for (size_t i = 0; i < s.size();) { const size_t a = i; sigue(s, i); v.push_back(s.substr(a, i - a)); } return v; }
static u32 hexa(const Json& j) { return (u32)strtoul(j.str().c_str(), nullptr, 16); }

Patentes& Patentes::get() { static Patentes p; return p; }
void Patentes::destroy() { tex_.destroy(); ind_.clear(); for (auto& c : ca_) c = Capa(); }
void Patentes::crea() { tex_.createArray(W, H, N, GL_SRGB8_ALPHA8, 8); tex_.filter(GL_LINEAR_MIPMAP_LINEAR, GL_LINEAR); tex_.wrap(GL_CLAMP_TO_EDGE); tex_.aniso(8); }

// ---------- De donde es y que dice ----------
bool Patentes::lee() {
    if (leido_) return j_.isObj(); leido_ = true; std::string t, err; static const char* F[3] = {"barlowc_semi", "barlowc_negrita", "patentes"};
    for (int i = 0; i < 3; i++) { Fuente& f = fu_[i]; f.info.resize(sizeof(stbtt_fontinfo)); if (!fs::read(fs::data(std::string("fuentes/") + F[i] + ".ttf"), f.d) || !stbtt_InitFont((stbtt_fontinfo*)f.info.data(), f.d.data(), 0)) { LOGE("patentes: falta la fuente %s", F[i]); f.d.clear(); } }
    if (!fs::readText(fs::data("mundo/patentes.json"), t) || !Json::parse(t, j_, &err)) { LOGE("patentes: no se pudo leer la lista: %s", err.c_str()); j_ = Json(); return false; } return true;
}
void Patentes::pone(Estilo& e, const Json& j) const { // cambia solo lo que trae
    auto s = [&](const char* k, std::string& v) { const Json& q = j[k]; if (!q.isNull()) v = q.str(); }; auto f = [&](const char* k, float& v) { v = (float)j[k].num(v); }; auto c = [&](const char* k, u32& v) { const Json& q = j[k]; if (!q.isNull()) v = q.str().empty() ? ~0u : hexa(q); };
    if (const Json& t = j_["tam"][j["t"].str().c_str()]; t.isArr()) { e.w = (float)t[(size_t)0].num(); e.h = (float)t[(size_t)1].num(); e.malla = t[(size_t)2].i(); static const float M[3] = {305, 400, 520}; e.esc = e.w / M[clampv(e.malla, 0, 2)]; e.y = (float)t[(size_t)3].num(); e.a = (float)t[(size_t)4].num(); e.an = (float)t[(size_t)5].num(); e.ac = (float)t[(size_t)6].num(); e.ap = (float)t[(size_t)7].num(); }
    s("s", e.s); s("s2", e.s2); s("cab", e.cab); s("pie", e.pie); s("ue", e.ue); s("der", e.der); s("sup", e.sup); s("alf", e.alf); s("al2", e.al2); s("dig", e.dig); s("n", e.n); s("c", e.c); f("y", e.y); f("a", e.a); f("an", e.an); f("ac", e.ac); f("ap", e.ap); c("k", e.k); c("kc", e.kc); c("kp", e.kp); c("ks", e.ks); c("kue", e.kue); c("borde", e.borde);
    e.letra = j["l"].i(e.letra); e.jp = j["jp"].b(e.jp); e.ar = j["ar"].b(e.ar); e.estre = j["estre"].b(e.estre); if (const Json& q = j["f"]; q.isArr()) { e.nf = 0; e.franjas = j["franjas"].b(false); for (auto& x : q.arr()) if (e.nf < 3) e.fondo[e.nf++] = hexa(x); }
}
dvec3 Patentes::casa(const dvec3& dir, u32 sem) const { // la mayoria es de ahi; algunos vienen de la zona y unos pocos, de lejos
    const float r = az(sem, 1); if (r < .82f || sem & LOCAL) return dir; const double km = r < .96f ? lerp(8., 110., (double)az(sem, 2)) : lerp(110., 520., sqr(az(sem, 2))), a = az(sem, 3) * TAU; const dmat3 E = enuBasis(dir); const dvec3 l = normalize(dir + (E.c[0] * std::cos(a) + E.c[1] * std::sin(a)) * (km * 1e3 / body(EARTH).radius));
    const Region A = regionDe(dir), B = regionDe(l); if (!memcmp(A.pais, B.pais, 2)) return l; const Json& P = j_["paises"]; if (P[A.pais]["isla"].b(false) || P[B.pais]["isla"].b(false)) return dir; return l;   // a una isla no se llega manejando
}
Patentes::Estilo Patentes::estilo(const dvec3& l, int clase, bool atras) {
    Estilo e; const Region G = regionDe(l); e.cod = G.pais; const Json& P = j_["paises"][G.pais]; pone(e, j_["base"]); { const Json& g = j_["estilos"][strf("%d", (int)G.estilo).c_str()]; if (!g.isNull()) pone(e, g); } for (auto& p : paisesDelMundo()) if (e.cod == p.r.pais) { e.n = G.estilo ? p.en : p.es; break; }
    if (P.isNull()) return e; e.cab.clear(); e.pie.clear(); const Json* Z = nullptr; if (!P["como"].isNull()) pone(e, j_["paises"][P["como"].str().c_str()]); pone(e, P);
    if (const Json& a = P["anc"]; a.isArr()) { double la, lo; dirGeo(l, la, lo); double m = -2; std::string z; for (auto& q : a.arr()) { const double d = dot(l, geoDir(q[(size_t)0].num() * DEG, q[(size_t)1].num() * DEG)); if (d > m) m = d, z = q[(size_t)2].str(); } e.c = z; e.n = z; if (const Json& q = P["z"][z.c_str()]; !q.isNull()) pone(e, q), Z = &q; }
    static const char* C[CLASES] = {"", "taxi", "bus", "carga", "moto", "oficial"}; const Json& K = P["clases"][C[clampv(clase, 0, CLASES - 1)]]; if (!K.isNull()) pone(e, K); if (Z) if (const Json& q = (*Z)["clases"][C[clampv(clase, 0, CLASES - 1)]]; !q.isNull()) pone(e, q); if (atras && !P["atras"].isNull()) pone(e, P["atras"]); return e;
}
std::string Patentes::serie(const Estilo& e, const std::string& f, u32 sem) const { // # cifra, ^ cifra del 1 al 9, @ letra, * hexadecimal, ~ letra del otro alfabeto, {c} codigo, {n} nombre del lugar; lo demas va tal cual
    const auto A = trozos(e.alf), B = trozos(e.al2), D = trozos(e.dig); std::string o; int k = 10; for (size_t i = 0; i < f.size();) { const size_t a = i; const u32 c = sigue(f, i); const float r = az(sem, k++); auto de = [&](const std::vector<std::string>& v, size_t n0 = 0) { if (v.size() > n0) o += v[minv(v.size() - 1, n0 + (size_t)(r * (float)(v.size() - n0)))]; };
        if (c == '#') de(D); else if (c == '^') de(D, 1); else if (c == '@') de(A); else if (c == '~') de(B); else if (c == '*') o += "0123456789ABCDEF"[minv(15, (int)(r * 16))]; else if (c == '{' && f.size() >= i + 2) { const char q = f[i]; i += 2; o += q == 'c' ? e.c : e.n; } else o += f.substr(a, i - a); }
    return o;
}
std::string Patentes::texto(const dvec3& dir, u32 sem, int clase) { if (!lee()) return ""; const Estilo e = estilo(casa(dir, sem), clase, false); const std::string& f = !e.s2.empty() && az(sem, 5) < .3f ? e.s2 : e.s; return std::string(e.cod) + " " + serie(e, f, sem) + " | " + serie(e, e.cab, sem) + " | " + serie(e, e.pie, sem); }

// ---------- Pintarla ----------
const Patentes::Fuente* Patentes::quien(u32 cp, int letra, int& g) const { for (int i : {letra, 2, 1 - letra}) if (!fu_[i].d.empty() && (g = stbtt_FindGlyphIndex((stbtt_fontinfo*)fu_[i].info.data(), (int)cp))) return &fu_[i]; g = 0; return nullptr; }
float Patentes::ancho(const std::string& t, float alto, int letra) { float x = 0; for (size_t i = 0; i < t.size();) { const u32 cp = sigue(t, i); int g, a = 0, b; if (const Fuente* f = quien(cp, letra, g)) stbtt_GetGlyphHMetrics((stbtt_fontinfo*)f->info.data(), g, &a, &b); else a = 260; x += (float)a; } return x * alto / 700.f; }   // las tres fuentes tienen 1000 unidades por eme y mayusculas de 700
void Patentes::letras(Lienzo& l, const std::string& t, float x, float y, float alto, float tope, u32 col, float ali, float rel, int letra) { // milimetros desde abajo a la izquierda; y: el medio de las mayusculas; tope: lo mas ancho que puede ser
    const float an = ancho(t, alto, letra); if (an <= 0) return; const float fx = minv(1.f, tope / an); float px = x - an * fx * ali; const float base = y - alto * .5f, e = alto / 700.f; const float c[3] = {(float)(col >> 16 & 255), (float)(col >> 8 & 255), (float)(col & 255)}; std::vector<u8> b;
    for (size_t i = 0; i < t.size();) { const u32 cp = sigue(t, i); int g, a = 0, lb; const Fuente* f = quien(cp, letra, g); if (!f) { px += 260 * e * fx; continue; } auto* I = (stbtt_fontinfo*)f->info.data(); stbtt_GetGlyphHMetrics(I, g, &a, &lb);
        const float X = px * l.sx, Y = (float)H - base * l.sy, ex = e * fx * l.sx, ey = e * l.sy; const int ix = (int)std::floor(X), iy = (int)std::floor(Y); int x0, y0, x1, y1; stbtt_GetGlyphBitmapBoxSubpixel(I, g, ex, ey, X - (float)ix, Y - (float)iy, &x0, &y0, &x1, &y1); const int w = x1 - x0, h = y1 - y0; px += (float)a * e * fx; if (w <= 0 || h <= 0 || w > W || h > H * 2) continue;
        b.assign((size_t)w * h, 0); stbtt_MakeGlyphBitmapSubpixel(I, b.data(), w, h, w, ex, ey, X - (float)ix, Y - (float)iy, g);
        for (int v = 0; v < h; v++) for (int u = 0; u < w; u++) { const int cx = ix + x0 + u, cy = iy + y0 + v; const float k = b[(size_t)v * w + u] / 255.f; if (k <= 0 || cx < 0 || cy < 0 || cx >= W || cy >= H) continue; u8* p = &l.px[((size_t)cy * W + cx) * 4]; for (int q = 0; q < 3; q++) p[q] = (u8)(p[q] + (c[q] - p[q]) * k + .5f); p[3] = (u8)maxv((float)p[3], k * rel * 255.f); } }
}
void Patentes::caja(Lienzo& l, float x0, float y0, float x1, float y1, float r, u32 col, float rel, float borde) { // rectangulo de puntas redondas, lleno o solo su filete
    const vec2 c((x0 + x1) * .5f, (y0 + y1) * .5f), m((x1 - x0) * .5f - r, (y1 - y0) * .5f - r); const float an = .5f / l.sx + .5f / l.sy; const float q[3] = {(float)(col >> 16 & 255), (float)(col >> 8 & 255), (float)(col & 255)};
    for (int y = maxv(0, (int)((float)H - y1 * l.sy) - 1); y < H && (float)H - (float)y > y0 * l.sy - 1; y++) for (int x = maxv(0, (int)(x0 * l.sx) - 1); x < W && (float)x < x1 * l.sx + 1; x++) {
        const vec2 p(std::fabs(((float)x + .5f) / l.sx - c.x) - m.x, std::fabs(((float)H - (float)y - .5f) / l.sy - c.y) - m.y); float d = length(vec2(maxv(p.x, 0.f), maxv(p.y, 0.f))) + minv(maxv(p.x, p.y), 0.f) - r; if (borde > 0) d = std::fabs(d + borde * .5f) - borde * .5f;
        const float k = clampv(.5f - d / an, 0.f, 1.f); if (k <= 0) continue; u8* o = &l.px[((size_t)y * W + x) * 4]; if (col != ~0u) for (int i = 0; i < 3; i++) o[i] = (u8)(o[i] + (q[i] - o[i]) * k + .5f); o[3] = (u8)maxv((float)o[3], k * rel * 255.f); }
}
void Patentes::pinta(const Estilo& e, u32 sem, Lienzo& l) {
    l.px.resize((size_t)W * H * 4); l.sx = W / e.w; l.sy = H / e.h; auto rgb = [](u32 c) { return vec3((float)(c >> 16 & 255), (float)(c >> 8 & 255), (float)(c & 255)); };
    for (int y = 0; y < H; y++) { const float t = ((float)y + .5f) / H; vec3 c = rgb(e.fondo[0]); if (e.nf > 1) { if (e.franjas) c = rgb(e.fondo[minv(e.nf - 1, (int)(t * (float)e.nf))]); else { const float q = t * (float)(e.nf - 1); const int i = minv(e.nf - 2, (int)q); c = lerp(rgb(e.fondo[i]), rgb(e.fondo[i + 1]), smoothstep(0.f, 1.f, q - (float)i)); } } for (int x = 0; x < W; x++) { u8* p = &l.px[((size_t)y * W + x) * 4]; p[0] = (u8)c.x; p[1] = (u8)c.y; p[2] = (u8)c.z; p[3] = 0; } }
    float x0 = e.w * .03f, x1 = e.w * .97f; const std::string& f = !e.s2.empty() && az(sem, 5) < .3f ? e.s2 : e.s; const std::string t = serie(e, f, sem); auto may = [](std::string s) { for (size_t i = 0; i < s.size(); i++) { if (s[i] >= 'a' && s[i] <= 'z') s[i] -= 32; else if ((u8)s[i] == 0xc3 && i + 1 < s.size() && (u8)s[i + 1] >= 0xa0) s[++i] -= 32; } return s; }; auto dice = [&](const std::string& q) { const size_t k = q.find("{N}"); return k == std::string::npos ? serie(e, q, sem) : may(serie(e, q, sem)); };
    if (!e.ue.empty()) { const float b = e.h * .40f; caja(l, 0, 0, b, e.h, 0, e.kue, 0); letras(l, e.ue, b * .5f, e.h * .20f, e.h * .17f, b * .8f, 0xffffff, .5f, 0, 1); if (e.estre) for (int i = 0; i < 12; i++) { const float a = (float)(i * TAU / 12); const vec2 c(b * .5f + std::cos(a) * b * .30f, e.h * .67f + std::sin(a) * b * .30f); caja(l, c.x - b * .052f, c.y - b * .052f, c.x + b * .052f, c.y + b * .052f, b * .052f, 0xf7d117, 0); } x0 = b + e.w * .012f; }
    if (!e.der.empty()) { const bool cl = e.kue == 0xffffff; const float b = e.h * .40f; caja(l, e.w - b, 0, e.w, e.h, 0, e.kue, 0); if (cl) caja(l, e.w - b * 1.32f, e.h * .06f, e.w - b * 1.30f, e.h * .94f, 0, e.k, 0); letras(l, dice(e.der), e.w - b * (cl ? .66f : .5f), e.h * (cl ? .60f : .22f), e.h * (cl ? .40f : .17f), b * (cl ? 1.05f : .82f), cl ? e.k : 0xffffff, .5f, cl ? .6f : 0, 1); x1 = e.w - b * (cl ? 1.36f : 1.f) - e.w * .012f; }
    float yt = e.h; if (!e.sup.empty()) { const float b = e.h * .23f; caja(l, 0, e.h - b, e.w, e.h, 0, e.ks, 0); letras(l, dice(e.sup), e.w * .5f, e.h - b * .5f, b * .52f, e.w * .72f, 0xffffff, .5f, 0, 1); yt -= b; }
    if (e.borde != ~0u) caja(l, e.w * .008f, e.w * .008f, e.w * .992f, e.h - e.w * .008f, 9, e.borde, .5f, 2.2f); else caja(l, 3, 3, e.w - 3, e.h - 3, 9, ~0u, .35f, 2.2f);
    const u32 kc = e.kc == ~0u ? e.k : e.kc, kp = e.kp == ~0u ? e.k : e.kp; const float cx = (x0 + x1) * .5f, an = (x1 - x0) * e.an, y = e.h * e.y, a = e.h * e.a;
    if (e.jp) { letras(l, dice(e.cab), cx, e.h * .80f, e.h * .24f, e.w * .62f, e.k, .5f, .8f, 0); letras(l, serie(e, "~", sem), e.w * .115f, e.h * .34f, e.h * .22f, e.w * .12f, e.k, .5f, .8f, 0); letras(l, t, e.w * .59f, e.h * .34f, e.h * .50f, e.w * .74f, e.k, .5f, 1, 1); return; }
    if (e.ar) { // arriba con cifras y letras arabigas, abajo lo mismo en latinas (Arabia Saudita)
        static const char *C[10] = {"٠", "١", "٢", "٣", "٤", "٥", "٦", "٧", "٨", "٩"}, *L[17] = {"Aا", "Bب", "Jح", "Dد", "Rر", "Sس", "Xص", "Tط", "Eع", "Gق", "Kك", "Lل", "Zم", "Nن", "Hه", "Uو", "Vى"}; std::string q; for (char c : t) { if (c >= '0' && c <= '9') q += C[c - '0']; else if (c == ' ') q += "  "; else for (auto* z : L) if (*z == c) q = q + (z + 1) + " "; }
        letras(l, q, cx, e.h * .74f, e.h * .34f, an, e.k, .5f, .8f, 1); letras(l, t, cx, e.h * .27f, e.h * .36f, an, e.k, .5f, 1, 1); caja(l, x0, e.h * .49f, x1, e.h * .505f, 0, e.k, .4f); return; }
    if (!e.cab.empty()) letras(l, dice(e.cab), e.w * .5f, yt - e.h * (e.ac * .5f + .055f), e.h * e.ac, e.w * .74f, kc, .5f, .25f, 1); if (!e.pie.empty()) letras(l, dice(e.pie), e.w * .5f, e.h * (e.ap * .5f + .045f), e.h * e.ap, e.w * .74f, kp, .5f, .25f, 1); letras(l, t, cx, y, a, an, e.k, .5f, 1, e.letra);
}
Patentes::Placa Patentes::de(const dvec3& dir, u32 sem, int clase, bool atras) {
    const u64 k = (u64)sem << 8 | (u64)clase << 1 | (u64)atras | 1ull << 63; if (auto it = ind_.find(k); it != ind_.end()) { ca_[it->second].uso = cua_; return ca_[it->second].p; } if (nuevas_ >= porCuadro || !lee()) return {};
    int m = 0; for (int i = 1; i < N; i++) if (ca_[i].uso < ca_[m].uso) m = i; if (ca_[m].uso == cua_) return {}; if (!tex_.id) crea(); nuevas_++; Capa& c = ca_[m]; if (c.clave) ind_.erase(c.clave); c.clave = k; c.uso = cua_; ind_[k] = m;
    const Estilo e = estilo(casa(dir, sem), clase, atras); static Lienzo l; pinta(e, sem, l); std::vector<u8> q = l.px, r(q.size()); for (int y = 0; y < H; y++) memcpy(&r[(size_t)y * W * 4], &q[(size_t)(H - 1 - y) * W * 4], (size_t)W * 4);   // v = 0 abajo
    glPixelStorei(GL_UNPACK_ALIGNMENT, 4); for (int v = 0, w = W, h = H; v < tex_.levels; v++) { glTextureSubImage3D(tex_.id, v, 0, 0, m, w, h, 1, GL_RGBA, GL_UNSIGNED_BYTE, r.data()); if (w == 1 && h == 1) break; r = downsample2(r.data(), w, h, true); w = maxv(1, w / 2); h = maxv(1, h / 2); } c.p = {m, e.malla, e.esc}; return c.p;
}

void Patentes::hoja(const std::string& archivo, int clase, bool atras) {
    if (!lee()) return; const auto& P = paisesDelMundo(); const auto L = lugaresDelMundo(false); std::vector<dvec3> d; std::vector<int> mejor(P.size(), -1); for (size_t i = 0; i < L.size(); i++) { const size_t p = (size_t)L[i].pais; if (p < P.size() && (mejor[p] < 0 || L[i].pob > L[(size_t)mejor[p]].pob)) mejor[p] = (int)i; }
    for (size_t p = 0; p < P.size(); p++) { const Json& q = j_["paises"][P[p].r.pais]; if (q["z"].isObj()) { for (auto& z : q["z"].items()) for (auto& a : q["anc"].arr()) if (a[(size_t)2].str() == z.first) { d.push_back(geoDir(a[(size_t)0].num() * DEG, a[(size_t)1].num() * DEG)); break; } } else if (mejor[p] >= 0) d.push_back(geoDir(L[(size_t)mejor[p]].lat * DEG, L[(size_t)mejor[p]].lon * DEG)); }
    const int cw = 210, ch = 108, nx = 9, ny = ((int)d.size() + nx - 1) / nx; std::vector<u8> o((size_t)nx * cw * ny * ch * 3, 70); for (size_t i = 0; i < d.size(); i++) { const Estilo e = estilo(d[i], clase, atras); static Lienzo l; pinta(e, 77u + (u32)i, l); const int w = 200, h = (int)(200 * e.h / e.w), X = (int)(i % nx) * cw + 5, Y = (int)(i / nx) * ch + (ch - h) / 2;
        for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) for (int q = 0; q < 3; q++) { float s = 0, n = 0; for (int v = y * H / h; v <= minv(H - 1, (y + 1) * H / h - 1); v++) for (int u = x * W / w; u <= minv(W - 1, (x + 1) * W / w - 1); u++) s += l.px[((size_t)v * W + u) * 4 + q], n++; o[(((size_t)(Y + y)) * nx * cw + X + x) * 3 + q] = (u8)(s / maxv(n, 1.f)); } LOGI("%3d %s %s %s", (int)i, e.cod.c_str(), e.n.c_str(), e.c.c_str()); }
    saveJPG(archivo, nx * cw, ny * ch, 3, o.data(), 92);
}

} // namespace ig

#include "game/craftview.h"

namespace ig {

static int sCanopy = -1, sCanopyBand = -1, sCross = -1, sTape = -1, sCord = -1, sBag = -1;
static vec3 pt(float a, float b, float c) { return {a, b, c}; }

// ---------- Mallas propias ----------
// La tela se guarda como coordenadas (gajo, altura) y el sombreador la infla: ver copa() en malla.vs.glsl.
static int makeCanopy(const char* name, const char* mat, int gores, double gapA, double gapB, bool cross) {
    auto& M = MeshLib::get(); std::vector<Vertex> v; std::vector<u32> ix; u8 mt = (u8)M.matId(mat), mc = (u8)M.matId("cuerda"); const int NR = 14, NS = 3;
    auto put = [&](float u, float w, float k, u8 m, float mask, vec2 uv) { Vertex q{}; q.pos = pt(u, w, k); q.nrm = octEncode({0, 0, 1}); q.tan = octEncode({1, 0, 0}); q.uv = uv; q.color = 0x000000ffu | ((u32)(mask * 255) << 16); q.mat = m; q.zone = 0; q.flags = 8; v.push_back(q); return (u32)v.size() - 1; };
    for (int g = 0; g < gores; g++) {
        if (cross && (g * 8 / gores) % 2) continue; float mask = g & 1 ? 1.f : 0.f; std::vector<u32> prev;
        for (int r = 0; r <= NR; r++) { float w = .06f + .94f * (float)r / NR; std::vector<u32> row; for (int s = 0; s <= NS; s++) { float u = (g + (float)s / NS) / gores; row.push_back(put(u, w, 0, mt, mask, {u * 8, w * 3})); } double mid = w - .47 / NR; if (r && !(mid > gapA && mid < gapB)) for (int s = 0; s < NS; s++) { u32 q[6] = {prev[s], row[s], row[s + 1], prev[s], row[s + 1], prev[s + 1]}; ix.insert(ix.end(), q, q + 6); } prev = row; }
        for (int e = 0; e < 1; e++) { float u = (float)g / gores; std::vector<u32> p0; for (int k = 0; k <= 6; k++) { std::vector<u32> row; for (int s = 0; s < 3; s++) row.push_back(put(u, 1 + k / 6.f, 1 + s / 3.f, mc, 0, {(float)s, k * 8.f})); if (k) for (int s = 0; s < 3; s++) { int n = (s + 1) % 3; u32 q[6] = {p0[s], row[s], row[n], p0[s], row[n], p0[n]}; ix.insert(ix.end(), q, q + 6); } p0 = row; } }
    }
    return M.addDynamic(name, v, ix);
}
static int makeTape() {
    auto& M = MeshLib::get(); std::vector<Vertex> v; std::vector<u32> ix; u8 mt = (u8)M.matId("nylon_naranja"); for (int k = 0; k <= 40; k++) for (int s = 0; s < 2; s++) { Vertex q{}; q.pos = pt((float)s, k / 40.f, 5); q.nrm = octEncode({0, 1, 0}); q.tan = octEncode({1, 0, 0}); q.uv = {s * .1f, k / 10.f}; q.color = 0xff; q.mat = mt; q.flags = 8; v.push_back(q); if (k && s) { u32 b = (u32)v.size() - 4, t[6] = {b, b + 1, b + 3, b, b + 3, b + 2}; ix.insert(ix.end(), t, t + 6); } } return M.addDynamic("_cinta", v, ix);
}
static int makeCord() {
    auto& M = MeshLib::get(); std::vector<Vertex> v; std::vector<u32> ix; u8 mt = (u8)M.matId("kevlar"); const int N = 6; for (int k = 0; k < 2; k++) for (int s = 0; s < N; s++) { float a = (float)(s * TAU / N); Vertex q{}; q.pos = pt(std::cos(a), std::sin(a), (float)k); q.nrm = octEncode({std::cos(a), std::sin(a), 0}); q.tan = octEncode({0, 0, 1}); q.uv = {s * .2f, k * 1.f}; q.color = 0xff; q.mat = mt; q.zone = (u8)(k * 255); v.push_back(q); } for (int s = 0; s < N; s++) { u32 n = (u32)((s + 1) % N), b = (u32)s, t[6] = {b, n, N + n, b, N + n, N + b}; ix.insert(ix.end(), t, t + 6); } return M.addDynamic("_cuerda", v, ix);
}
void initCraftView() { sCanopy = makeCanopy("_copa", "nylon_librea", 24, 2, 3, false); sCanopyBand = makeCanopy("_copa_banda", "nylon_librea", 24, .66, .74, false); sCross = makeCanopy("_copa_cruz", "nylon_librea", 24, 2, 3, true); sBag = makeCanopy("_copa_bolsa", "bolsa_plastica", 8, 2, 3, false); sTape = makeTape(); sCord = makeCord(); }

// ---------- Ubicar una pieza y sus partes moviles ----------
static dquat AX(const dvec3& a, double r) { return dquat::axisAngle(a, r); }
static const dvec3 X0(1, 0, 0), Y0(0, 1, 0), Z0(0, 0, 1);
static dquat tilt(const dvec2& g) { dvec3 d(std::sin(g.x), std::sin(g.y), 0); double k = length(d); if (k < 1e-9) return {}; return AX(normalize(cross(Z0, d)), std::asin(minv(k, 1.))); }   // lleva +Z hacia la fuerza

void placePart(const PartRef& r, const Pose& s, std::vector<Piece>& out) {
    auto& M = MeshLib::get(); const PartDef& d = *r.def; const Mesh* m = M.find(d.malla ? d.malla->id : d.id); if (!m) m = M.find("cubesat"); if (!m) return;
    const float S = (float)(r.D / (d.malla ? d.malla : &d)->d[2]); auto fit = [&](Piece& p, double L, double Ld) { double w = Ld * S; if (Ld <= 0) return; p.zk = 1; if (p.m->kmin > 0 && L < w * p.m->kmin && L > 0) p.zk = (float)(L / (w * p.m->kmin)); p.dz = (float)(L - w * p.zk); };
    Piece b; b.m = m; b.p = r.pos; b.q = r.rot; b.s = S; b.main = true; b.mirror = r.mirror ? -1.f : 1.f; if (m->baseLen > 0) fit(b, r.L, m->baseLen);
    if (m->centered) b.p = b.p - b.q * dvec3(0, 0, b.dz * .5); else if (const double an = m->extra["ancla"].num(0); an > 0) b.p = b.p - b.q * dvec3(0, 0, b.dz * an);   /* brazos que se agarran de arriba y crecen hacia el suelo */
    if (d.cone() && r.D2 > 0) { b.taper = (float)((r.D2 / r.D) / (d.d2 / d.d[2])); b.coneK = (float)((d.d2 - d.d[2]) / (2 * maxv(1e-6, d.l[2])) - (r.D2 - r.D) / (2 * maxv(1e-6, r.L))); }
    if (d.type == PT::Fairing && s.half >= 0) b.hide = true; size_t ib = out.size(); out.push_back(b);
    const double dep = clampv((double)s.dep, 0., 1.), ease = dep * dep * (3 - 2 * dep); static thread_local std::string nm; auto child = [&](const Socket& k, const char* suf) { nm = m->name; nm += "__"; nm += suf; const Mesh* c = M.find(nm); return c; };
    auto add = [&](const Mesh* c, const dvec3& p, const dquat& q, int sub) -> Piece& { Piece x; x.m = c; x.p = p; x.q = q; x.s = S; x.sub = sub; out.push_back(x); return out.back(); };
    int nsub = 0; const auto& SK = m->sockets; const Piece B = b; bool rover = d.type == PT::Rover || d.type == PT::RoverWheel;
    for (size_t i = 0; i < SK.size(); i++) {
        const Socket& k = SK[i]; std::string base = k.name; int idx = 0; { size_t e = base.size(); while (e && isdigit((unsigned char)base[e - 1])) e--; if (e < base.size()) idx = atoi(base.c_str() + e); base.resize(e); }
        const Mesh* c = child(k, base == "pivote" ? "campana" : base.c_str()); if (!c) continue; dvec3 p = B.at(k); dquat q = B.rot(k); int sub = ++nsub * 16;
        if (base == "pivote") { dvec2 g = s.gim; if (d.type == PT::Engine && m->socket("pivote1")) { dvec3 o = dquat(k.rot) * X0; g.x += -o.y * s.roll; g.y += o.x * s.roll; } Piece& x = add(c, p, B.q * tilt(g) * dquat(k.rot), sub); if (c->baseLen > 0) fit(x, r.L, c->baseLen); x.hot = true; }
        else if (base == "vernier") { add(c, p, q * AX(X0, s.roll), sub).hot = true; }
        else if (base == "mitad") { if (s.half >= 0 && idx != s.half) continue; Piece& x = add(c, p, q, sub); fit(x, r.L, c->baseLen); x.p = B.p + B.q * (dvec3(k.pos) * S); if (s.half < 0 && dep > 0) x.p = x.p + q * dvec3(ease * r.D * .45, 0, 0); }
        else if (base == "timon") { Piece& x = add(c, p, q * AX(X0, s.defl), sub); if (c->baseLen > 0) fit(x, r.L, c->baseLen); if (c->centered) x.p = x.p - x.q * dvec3(0, 0, x.dz * .5); }
        else if (base == "flap") { Piece& x = add(c, p, q * AX(Z0, (r.mirror ? -1 : 1) * dep * PI / 2), sub); fit(x, r.L, c->baseLen); if (c->centered) x.p = x.p - x.q * dvec3(0, 0, x.dz * .5); }
        else if (base == "rejilla") { Piece& x = add(c, p, q * AX(Y0, -(1 - ease) * PI / 2) * AX(X0, s.defl), sub); fit(x, r.L, c->baseLen); }
        else if (base == "pata") {
            double a = m->extra["pliega"].num(0) * DEG * (1 - ease), ext = m->extra["extiende"].num(0) * S * (1 - ease); dquat ql = q * AX(Y0, a); dvec3 pl = p + q * dvec3(0, 0, ext); add(c, pl, ql, sub);
            nm = m->name + "__tirante"; const Mesh* t = M.find(nm); const Socket *a0 = m->socket("anclaje"), *a1 = c->socket("tirante"); if (t && a0 && a1) { dvec3 u = B.at(*a0), w = pl + ql * dvec3(a1->at(S)), e = w - u; double l = length(e); if (l > 1e-3) { dvec3 z = e / l, y = normalize(cross(z, B.q * Y0)); Piece& x = add(t, u, fromMat3(dmat3(cross(y, z), y, z)), sub + 1); x.dz = (float)(l - t->baseLen * S); } }
        }
        else if (base == "petalo") add(c, p, q * AX(Y0, -ease * 68 * DEG), sub);
        else if (base == "globo") { if (d.type != PT::Habitat && dep < .02) continue; double g = d.type == PT::Habitat ? mixd(.52, 1, ease) : mixd(.15, 1, ease); Piece& x = add(c, p, q, sub); x.s = (float)(S * g); }
        else if (base == "rueda") { double st = rover ? s.steer * (k.pos.x > .2 * m->box.hi.x ? 1 : k.pos.x < -.2 * m->box.hi.x ? -1 : 0) : 0; bool inv = (dquat(k.rot) * Y0).y < 0; add(c, p, B.q * AX(Z0, st) * dquat(k.rot) * AX(Y0, inv ? -s.spin : s.spin), sub); }
        else if (base == "plato") { Piece& x = add(c, p, q, sub); if (d.x["abre"].num(0) > 0) x.s = (float)(S * mixd(.35, 1, ease)); }
        else if (base == "tapa") add(c, p, q * AX(X0, m->extra["cierra"].num(0) * DEG * (1 - ease)), sub);
        else if (base == "broca") { Piece& x = add(c, p - B.q * dvec3(0, 0, m->extra["baja"].num(0) * S * ease), q * AX(Z0, s.spin), sub); if (c->baseLen > 0) fit(x, r.L, c->baseLen); }
        else if (base == "panel") {
            const Socket* nx = c->socket("sig"); double al = d.xn("alas"); int n = al > 0 ? (int)al : m->extra["gajos"].num(0) > 0 ? (int)m->extra["gajos"].num() : maxv(1, (int)m->extra["tramos"].num(1));
            if (m->extra["gajos"].num(0) > 0) { for (int g = 0; g < n; g++) { Piece& x = add(c, p + q * dvec3(0, 0, g * .002 * S), q * AX(Z0, TAU / n * g * ease), sub + g); if (g && dep < .02) { out.pop_back(); break; } (void)x; } continue; }
            dquat h = q; if (al > 0 || c->axX) { double k1 = smoothstep(.92, 1., dep); if (k1 > 0 && length2(s.sun) > .5 && d.type == PT::Panel) { dvec3 u = rotInv(q, s.sun); h = q * AX(X0, k1 * std::atan2(-u.z, -u.y)); } }
            if (c->axX) { Piece& x = add(c, p, h, sub); x.dz = (float)(-c->baseLen * S * (1 - ease)); continue; }
            double first = al > 0 ? 90 : m->extra["dobla"].num(90); dquat qk = h * AX(Z0, first * DEG * (1 - ease)); dvec3 pk = p;
            for (int g = 0; g < n; g++) { size_t id = out.size(); Piece& x = add(c, pk, qk, sub + g); if (c->baseLen > 0) { fit(x, r.L, c->baseLen); if (c->centered) x.p = x.p - x.q * dvec3(0, 0, x.dz * .5); } if (!nx) break; dvec3 sp(nx->pos); pk = pk + qk * (sp * S); if (dep < .999) pk = pk + qk * dvec3(0, (g & 1 ? 1 : -1) * .012 * S * (1 - ease), 0); qk = qk * dquat(nx->rot) * AX(Z0, (g & 1 ? 1 : -1) * 179. * DEG * (1 - ease)); (void)id; }
        }
        else if (base == "puerta") { Piece& x = add(c, p, q * AX(X0, ease * d.xn("puerta_ang", 110) * DEG), sub); x.dz = b.dz; x.zk = b.zk; x.p = x.p - x.q * dvec3(0, 0, k.zone * b.dz); }   // hoja de la bodega: gira sobre su bisagra; se estira con las zonas de la nariz entera
        else { Piece& x = add(c, p, q, sub); if (c->baseLen > 0 && c->baseLen == m->baseLen) x.dz = b.dz; }
    }
    // El agua de las botellas no tiene enganche propio: comparte el origen.
    if (d.type == PT::Bottle && s.water > .005f) { nm = m->name + "__agua"; if (const Mesh* a = M.find(nm)) { Piece& x = add(a, b.p, b.q, 8); x.dz = b.dz; x.zk = b.zk; } }
    if (d.type == PT::Habitat && d.x["infla"].num(0) > 0 && !m->socket("globo")) { nm = m->name + "__globo"; if (const Mesh* a = M.find(nm)) { double g = mixd(.5, 1, ease); Piece& x = add(a, b.p, b.q, 9); if (a->baseLen > 0) fit(x, r.L, a->baseLen); x.s = (float)(S * g); (void)ib; } }
}

PartRef refOf(const CraftPart& p, const dvec3& o, const dquat& q) { PartRef r; r.def = p.def; r.ph = &p.ph; r.cfg = &p.cfg; r.paint = &p.paint; r.D = p.D; r.L = p.L; r.D2 = p.D2; r.pos = o + q * p.pos; r.rot = q * p.rot; r.uid = p.uid; r.zc = p.pos.z; r.mirror = p.mirror; return r; }
PartRef refOf(const VPart& p, const dvec3& o, const dquat& q) { PartRef r; r.def = p.def; r.ph = &p.ph; r.cfg = &p.cfg; r.paint = &p.paint; r.D = p.D; r.L = p.L; r.D2 = p.D2; r.pos = o + q * p.pos; r.rot = q * p.rot; r.uid = p.uid; r.zc = p.pos.z; r.mirror = p.mirror; return r; }

static bool finLike(const PartDef& d) { return d.type == PT::Fin || d.type == PT::Flap || d.type == PT::GridFin || d.type == PT::Panel; }
static void drawChute(std::vector<MeshDraw>& out, const PartRef& r, const Pose& s, const dvec3& at, u64 key) {
    const PartDef& d = *r.def; double k = r.D / d.d[2], area = d.xn("area") * k * k, D0 = std::sqrt(4 * area / PI); const std::string cl = d.x["clase"].str(); int n = cl == "racimo" ? maxv(1, (int)d.xn("n", 3)) : 1; if (n > 1) D0 /= std::sqrt((double)n); dvec3 up = normalize(s.cdir); const double ech = s.echada * s.echada * (3 - 2 * s.echada); dquat q0 = fromTo(Z0, up);
    if (ech > 0 && s.suelo > 0) { // desinflada: se acuesta hacia donde sopla el viento, con las cuerdas bajando hasta el suelo
        const dvec3 U = normalize(at); dvec3 H = s.viento - U * dot(s.viento, U); if (length(H) < 1e-3) H = anyPerp(U); H = normalize(H); const double sn = clampv((length(at) - s.suelo) / (D0 * 1.1), 0., .9); up = normalize(lerp(up, H * std::sqrt(1 - sn * sn) - U * sn, ech)); dvec3 X = U - up * dot(U, up); X = length(X) > .05 ? normalize(X) : anyPerp(up); q0 = fromMat3(dmat3(X, cross(up, X), up)); }
    MeshDraw m; m.mesh = cl == "cinta" ? sTape : cl == "bolsa" ? sBag : cl == "cruz" ? sCross : cl == "dgb" || cl == "cintas" ? sCanopyBand : sCanopy; const Paint& P = *r.paint; m.skin.c1 = srgb(P.c[2]); m.skin.c2 = cl == "bolsa" ? srgb(0xf4f4f8) : srgb(0xf2f0ea); m.skin.c3 = srgb(P.c[1]); m.skin.wear = P.wear; m.diam = (float)D0; m.heat = 290; m.pos = at; m.scale = (float)D0;
    if (cl == "cinta") { m.dz = 1; m.taper = 1; m.scale = (float)(std::sqrt(area * 8)); m.rot = quat(q0); m.key = key + 900; out.push_back(m); return; }
    float g = clampv(s.infl, .02f, 1.f); m.dz = g; m.taper = cl == "bolsa" ? .75f : d.level >= 3 ? 1.35f : 1.05f; if (n > 1) m.taper = 1.6f; m.coneK = (float)ech;
    for (int i = 0; i < n; i++) { dquat q = q0; if (n > 1) { double a = i * TAU / n + .4, inc = .27 * g; q = ech > 0 ? q * AX(X0, (i - (n - 1) * .5) * .34 * ech) * AX(Z0, a * (1 - ech)) * AX(Y0, inc * (1 - ech)) : q * AX(Z0, a) * AX(Y0, inc); } m.rot = quat(normalize(q)); m.seed = (float)(hash01(hash3(r.uid, i, 5)) ); m.key = key + 900 + (u64)i; out.push_back(m); }
}

void drawPart(std::vector<MeshDraw>& out, const PartRef& r, const Pose& s, u64 key, double t) {
    static thread_local std::vector<Piece> ps; ps.clear(); PartRef rr = r; auto& M = MeshLib::get(); const PartDef& d = *r.def; const Paint& P = *r.paint; (void)t;
    if (s.popped) { // la punta que salto para dejar salir la tela: cuelga del cordon y despues queda tirada en el pasto
        const dvec3 dn = -normalize(s.cdir), sd = anyPerp(dn), U = s.suelo > 0 ? normalize(r.pos) : -dn, ax = r.rot * Z0; const double bal = s.echada > .5 ? 0 : std::sin(t * 1.7 + r.uid) * .22, R0 = s.suelo + r.D * .5; dvec3 p = r.pos + normalize(dn + sd * (.3 + bal)) * (r.D * 6 + .25); dquat q = fromTo(Z0, normalize(dn + sd * (.35 + bal)));
        if (s.suelo > 0) { dvec3 h = ax - U * dot(ax, U); h = length(h) > .15 ? normalize(h) : anyPerp(U); const dvec3 l = cross(U, h); const double a = std::asin(minv(.9, r.D * .5 / r.L)), k = s.echada * s.echada * (3 - 2 * s.echada); dvec3 pe = r.pos + h * (r.D * 2.4 + .1) + l * (r.D * 2.8); pe = normalize(pe) * R0; const dquat qe = fromTo(Z0, normalize(h * (.5 * std::cos(a)) + l * (.86 * std::cos(a)) - U * std::sin(a))); p = lerp(p, pe, k); q = slerp(q, qe, k); if (length(p) < R0) p = normalize(p) * R0; }
        rr.pos = p; rr.rot = normalize(q); const dvec3 e = p - r.pos; const double l = length(e), rad = clampv(r.D * .012, .0006, .004); if (l > .02) { MeshDraw m; m.mesh = sCord; m.pos = r.pos; m.rot = quat(fromTo(Z0, e / l)); m.scale = (float)rad; m.dz = (float)(l - rad); m.heat = 290; m.key = key + 950; out.push_back(m); }
    }
    placePart(rr, s, ps); const int des = P.design.empty() ? -1 : M.designId(P.design); const Design* D = des >= 0 ? &M.designs[(size_t)des] : nullptr; const bool pl = finLike(d);
    for (auto& p : ps) {
        if (p.hide || !p.m->lods) continue; MeshDraw m; m.mesh = p.m->id; m.pos = p.p; m.rot = quat(p.q); m.scale = p.s; m.dz = p.dz; m.taper = p.taper; m.coneK = p.coneK; m.zk = p.zk; m.mirror = p.mirror; m.diam = (float)maxv(r.D, .01); m.mark = s.mark; m.key = key ? key + (u64)p.sub : 0;
        m.skin.c1 = srgb(P.c[0]); m.skin.c2 = srgb(P.c[1]); m.skin.c3 = srgb(P.c[2]); m.skin.wear = P.wear; m.skin.foam = r.cfg && r.cfg->paint; m.skin.soot = clampv(P.soot + s.soot, 0.f, 1.f); m.heat = p.hot ? maxv(s.hot, s.heat) : s.heat; m.seed = (float)hash01(hash3(r.uid, 17, 3)); m.planar = pl;
        if (D && (p.main || p.m->paintable)) { double L = maxv(r.L, 1e-3), C = maxv(PI * r.D * maxv((double)D->per, .01), 1e-3); m.skin.design = des; double z0 = p.m->centered ? L * .5 : 0; if (D->mode == 0) { m.skin.vs = (float)(p.zk / L); m.skin.v0 = (float)(z0 / L); } else if (D->mode == 1) { m.skin.vs = (float)(p.zk / C); m.skin.v0 = (float)std::fmod((r.zc + z0) / C, 64.); } else if (D->mode == 2) { m.skin.vs = (float)(p.zk / C); m.skin.v0 = (float)(z0 / C); } else { m.skin.vs = (float)(p.zk / C); m.skin.v0 = (float)(1 - (L - z0) / C); } }
        if (p.sub == 8 && d.type == PT::Bottle) { double h = r.L * (.10 + .86 * std::pow((double)clampv(s.water, 0.f, 1.f), .92)) / p.zk; m.skin.soot = (float)(-1 - h); m.skin.wear = 0; }
        out.push_back(m);
    }
    if (d.type == PT::Chute && s.infl > .015f && !ps.empty()) { const Socket* k = ps[0].m->socket("copa"); drawChute(out, rr, s, (k ? ps[0].at(*k) : rr.pos + rr.rot * dvec3(0, 0, r.L)) + rr.rot * dvec3(0, 0, s.boca), key); }
}

double partIcon(const PartDef& d, std::vector<MeshDraw>& out) {
    CraftPart c; c.def = &d; c.D = d.d[2]; c.L = d.l[2]; c.D2 = d.cone() ? d.d2 : 0; c.uid = 7; c.ph = partPhys(d, c.D, c.L, c.D2, c.cfg); c.paint.wear = .3f; Pose s; s.dep = d.type == PT::Leg || d.type == PT::GridFin || d.type == PT::Antenna ? 1.f : 0.f; s.water = .35f; size_t i0 = out.size(); drawPart(out, refOf(c, {}, {}), s, 0, 0);
    AABB b; for (size_t i = i0; i < out.size(); i++) { auto& m = out[i]; const Mesh& q = MeshLib::get().at(m.mesh); for (int k = 0; k < 8; k++) { vec3 p(k & 1 ? q.box.hi.x : q.box.lo.x, k & 2 ? q.box.hi.y : q.box.lo.y, k & 4 ? q.box.hi.z : q.box.lo.z); p = p * m.scale; if (q.axX) p.x += k & 1 ? m.dz : 0; else p.z = p.z * m.zk + (k & 4 ? m.dz : 0); b.add(vec3(m.pos + dquat(m.rot) * dvec3(p))); } } dvec3 c0(b.center()); for (size_t i = i0; i < out.size(); i++) out[i].pos = out[i].pos - c0; return length(b.ext());
}

// ---------- Vuelo ----------
CraftView& CraftView::get() { static CraftView v; return v; }
static u64 kOf(const Vessel& v, const VPart& p) { return ((u64)v.id << 32) | ((u64)(u32)p.uid << 11); }
void CraftView::tick(const World& w, double dt) {
    double ks = 1 - std::exp(-dt * 9); for (auto& v : w.vessels) { if (!v) continue; bool fast = false; dvec3 vg; for (auto& p : v->parts) {
        bool eng = p.is(PT::Engine) || p.is(PT::SolidL) || p.is(PT::SolidS) || p.is(PT::Hybrid), wh = p.is(PT::Rover) || p.is(PT::RoverWheel), mv = p.is(PT::GridFin) || p.def->xn("movil") > 0 || p.is(PT::JetVane); if (p.is(PT::Chute) && p.dep > .015) { An& a = an_[kOf(*v, p)]; a.seen = 0; a.echada = (float)clampv(a.echada + ((v->rest || v->nTouch > 0) && p.dep < .8 ? dt * .9 : -dt * 2), 0., 1.); continue; } if (p.popped) { An& a = an_[kOf(*v, p)]; a.seen = 0; a.echada = (float)clampv(a.echada + (v->rest || v->nTouch > 0 ? dt * 2.2 : -dt * 3), 0., 1.); continue; } if (!eng && !wh && !mv && !p.is(PT::Drill)) continue; An& a = an_[kOf(*v, p)]; a.seen = 0;
        if (eng) { double on = p.thrust > 0 ? 1 : 0; bool rad = p.is(PT::Engine) && (p.e.vac || p.e.cycle == Cycle::Pressure || p.e.cycle == Cycle::Ion || p.e.cycle == Cycle::Nuclear); double Tg = on ? (rad ? 1330 : p.is(PT::Engine) ? 560 : 1050) : 290; a.hot += (float)((Tg - a.hot) * (1 - std::exp(-dt / (on ? 2.6 : 9.)))); a.gim = a.gim + (p.gim - a.gim) * ks; }
        if (mv) a.defl += (float)((p.defl - a.defl) * ks); if (p.is(PT::Drill)) a.spin = (float)std::fmod(a.spin + dt * 9 * (p.dep > .5 ? 1 : 0), TAU);
        if (wh) { if (!fast) { fast = true; vg = v->v - cross(bodyOmega(v->body, w.t), v->r); } dvec3 f = v->q * (p.rot * X0); double rr = maxv(.03, p.def->wheelR > 0 ? p.def->wheelR * p.D / p.def->d[2] : p.D / 2); if (p.is(PT::RoverWheel)) { dvec3 ax = v->q * (p.rot * X0), u = normalize(v->r); f = normalize(cross(ax, u)); } a.spin = (float)std::fmod(a.spin + dot(vg, f) / rr * dt, TAU); a.steer += (float)((v->ctl.steer * .5 - a.steer) * ks); }
    } }
    for (auto it = an_.begin(); it != an_.end();) { it->second.seen += dt; it = it->second.seen > 5 ? an_.erase(it) : std::next(it); }
}
Pose CraftView::pose(const World& w, const Vessel& v, size_t i, const dquat& bodyRot) const {
    const VPart& p = v.parts[i]; Pose s; s.dep = (float)p.dep; s.heat = (float)p.T; s.soot = (float)p.soot; s.half = p.half ? p.halfId : -1; s.popped = p.popped; dquat Q = bodyRot.conj() * v.q; s.sun = sunDirFixed(v.body, w.t); auto it = an_.find(kOf(v, p)); if (it != an_.end()) { const An& a = it->second; s.hot = a.hot; s.spin = a.spin; s.steer = a.steer; s.gim = a.gim; s.defl = a.defl; } else { s.gim = p.gim; s.defl = (float)p.defl; }
    if (p.is(PT::Chute)) { s.infl = (float)p.dep; s.boca = (float)p.boca; s.torn = p.torn; s.dep = 0; s.cdir = length2(p.cdir) > .1 ? bodyRot.conj() * p.cdir : bodyRot.conj() * normalize(v.r); if (v.fl.agl < 80) { s.suelo = length(v.r) - v.fl.agl; const dvec3 U = bodyRot.conj() * normalize(v.r), wd = enuBasis(U) * windAt(v.body, 6, 0, w.wx.wind, w.wx.dir); s.viento = length(wd) > .05 ? wd : Q * (p.rot * Z0); if (it != an_.end()) s.echada = it->second.echada; else if (v.rest) s.echada = 1; } } else if (p.popped) { dvec3 c = normalize(v.r); for (auto& q : v.parts) if (q.is(PT::Chute) && q.dep > .02 && length2(q.cdir) > .1) { c = q.cdir; break; } s.cdir = bodyRot.conj() * c; if (v.fl.agl < 60) s.suelo = length(v.r) - v.fl.agl; if (it != an_.end()) s.echada = it->second.echada; else if (v.rest) s.echada = 1; }
    if (p.is(PT::Bottle)) s.water = v.ws.V > 1e-9 ? (float)clampv(v.ws.mw / (v.ws.V * 998), 0., 1.) : 0; if (p.is(PT::Satellite)) s.dep = (float)p.dep;
    for (auto& e : v.eff) if (e.part == (int)i && e.kind == 3) s.roll = (float)(e.u * .2); return s;
}
void CraftView::draw(Renderer& R, const World& w, const Vessel& v, const dquat& bodyRot, double lod) {
    dquat Q = normalize(bodyRot.conj() * v.q); dvec3 o = bodyRot.conj() * v.origin(); tmp_.clear();
    for (size_t i = 0; i < v.parts.size(); i++) { const VPart& p = v.parts[i]; const bool tela = p.is(PT::Chute) && p.dep > .015;   /* el paquete es chico y va adentro, pero la copa se ve de lejos */
        if (lod > 0 && !tela && (p.shield || maxv(p.D, p.L) < lod)) continue; Pose s = pose(w, v, i, bodyRot); if (hover && p.uid == hover) s.mark = 1; if (sel && p.uid == sel) s.mark = 2; drawPart(tmp_, refOf(p, o, Q), s, kOf(v, p), w.t); }
    for (auto& m : tmp_) R.add(m);
    if (v.ctl.lights) for (size_t i = 0; i < v.parts.size(); i++) { const VPart& p = v.parts[i]; if (!p.is(PT::Light) && !p.is(PT::Drill) && !p.is(PT::Rover)) continue; dvec3 q0; dquat q1; if (socket(v, (int)i, "luz", bodyRot, q0, q1) || socket(v, (int)i, "luz0", bodyRot, q0, q1)) { LightDef l; l.pos = q0; l.spot = true; l.dir = vec3(q1 * Z0); l.cosAng = .82f; l.radius = (float)(60 + 120 * p.D); l.color = vec3(1, .95f, .86f) * (float)(30 + 260 * p.D); R.add(l); } }
}
bool CraftView::socket(const Vessel& v, int part, const char* name, const dquat& bodyRot, dvec3& p, dquat& q) const {
    if (part < 0 || part >= (int)v.parts.size()) return false; dquat Q = normalize(bodyRot.conj() * v.q); dvec3 o = bodyRot.conj() * v.origin(); static thread_local std::vector<Piece> ps; ps.clear(); Pose s; s.dep = (float)v.parts[(size_t)part].dep; placePart(refOf(v.parts[(size_t)part], o, Q), s, ps); for (auto& k : ps) if (const Socket* x = k.m->socket(name)) { p = k.at(*x); q = k.rot(*x); return true; } return false;
}
void CraftView::nozzles(const World& w, const Vessel& v, const dquat& bodyRot, std::vector<NozzleW>& out) const {
    dquat Q = normalize(bodyRot.conj() * v.q); dvec3 o = bodyRot.conj() * v.origin(); static thread_local std::vector<Piece> ps;
    for (size_t i = 0; i < v.parts.size(); i++) { const VPart& p = v.parts[i]; if (!(p.is(PT::Engine) || p.is(PT::SolidL) || p.is(PT::SolidS) || p.is(PT::Hybrid) || p.is(PT::Escape) || p.is(PT::WaterNozzle))) continue; ps.clear(); placePart(refOf(p, o, Q), pose(w, v, i, bodyRot), ps); size_t n0 = out.size();
        for (auto& k : ps) for (auto& x : k.m->sockets) if (x.name.rfind("fuego", 0) == 0) { NozzleW z; z.p = k.at(x); z.d = -(k.rot(x) * Z0); z.re = maxv(.002, (double)x.size * k.s / 2); z.part = (int)i; out.push_back(z); }
        if (out.size() == n0) { NozzleW z; z.p = o + Q * p.pos; z.d = -(Q * (p.rot * Z0)); z.re = maxv(.002, p.is(PT::WaterNozzle) ? p.D * .5 : p.is(PT::Engine) ? p.e.de * .5 : p.s.de > 0 ? p.s.de * .5 : p.D * .35); z.part = (int)i; out.push_back(z); } }
}

// Rayo contra una pieza: cuerpos de revolucion por rodajas, lo demas por su caja.
bool hitPart(const PartRef& p, const dvec3& ro, const dvec3& rd, double& t, dvec3& lp) {
    dvec3 o = rotInv(p.rot, ro - p.pos), d = rotInv(p.rot, rd); double best = 1e30; bool ok = false; auto keep = [&](double k) { if (k > 1e-4 && k < best) { best = k; ok = true; } };
    if (losetas(*p.def)) { // media cascara del lado de -Y: se toca la cara de afuera
        const bool pu = p.def->x["punta"].b(); const int N = pu ? 10 : 1; const double Rb = p.D / 2 * 1.025; for (int i = 0; i < N; i++) { const double z0 = p.L * i / N, z1 = p.L * (i + 1) / N, r0 = pu ? ojiva(Rb, p.L, z0 / p.L) : Rb, r1 = pu ? ojiva(Rb, p.L, z1 / p.L) : Rb, k = (r1 - r0) / maxv(z1 - z0, 1e-9), a0 = r0 - k * z0, A2 = d.x * d.x + d.y * d.y - k * k * d.z * d.z, B2 = o.x * d.x + o.y * d.y - k * d.z * (a0 + k * o.z), C2 = o.x * o.x + o.y * o.y - sqr(a0 + k * o.z), q = B2 * B2 - A2 * C2; if (q < 0 || std::fabs(A2) < 1e-14) continue; for (int s = -1; s <= 1; s += 2) { const double u = (-B2 + s * std::sqrt(q)) / A2, z = o.z + d.z * u; if (z >= z0 && z <= z1 && o.y + d.y * u <= 0 && a0 + k * z >= 0) keep(u); } }
        if (ok) { t = best; lp = o + d * best; } return ok; }
    bool lat = p.ph->lateral || p.def->type == PT::Rover || p.def->type == PT::Satellite || (p.def->rad == 1);
    if (lat) {
        const PartDef& dm = p.def->malla ? *p.def->malla : *p.def; const Mesh* m = MeshLib::get().find(dm.id); dvec3 lo, hi; double S = p.D / dm.d[2]; if (m) { lo = dvec3(m->box.lo) * S; hi = dvec3(m->box.hi) * S; double dz = m->baseLen > 0 ? p.L - m->baseLen * S : 0; if (m->axX) hi.x += dz; else if (m->centered) { lo.z -= dz / 2; hi.z += dz / 2; } else hi.z += dz; } else { lo = {0, -p.D / 2, -p.L / 2}; hi = {maxv(p.ph->depth, .01), p.D / 2, p.L / 2}; }
        double e = minv(p.D, p.L) * .02; lo = lo - dvec3(e); hi = hi + dvec3(e); double t0 = -1e30, t1 = 1e30; for (int k = 0; k < 3; k++) { double a = (&o.x)[k], b = (&d.x)[k], l = (&lo.x)[k], h = (&hi.x)[k]; if (std::fabs(b) < 1e-12) { if (a < l || a > h) return false; continue; } double u = (l - a) / b, v = (h - a) / b; if (u > v) std::swap(u, v); t0 = maxv(t0, u); t1 = minv(t1, v); } if (t0 > t1 || t1 < 0) return false; keep(t0 > 0 ? t0 : t1);
    } else {
        const int N = p.def->type == PT::Nose || p.def->type == PT::Fairing || p.def->type == PT::Capsule || p.def->type == PT::Tank || p.def->type == PT::Bottle ? 10 : 1; auto R = [&](double z) { return N == 1 ? mixd(p.ph->rb, p.ph->rt, z / maxv(p.L, 1e-9)) : radiusAt(*p.def, *p.ph, z); };
        for (int i = 0; i < N; i++) { double z0 = p.L * i / N, z1 = p.L * (i + 1) / N, r0 = R(z0 + 1e-6), r1 = R(z1 - 1e-6), k = (r1 - r0) / maxv(z1 - z0, 1e-9), a0 = r0 - k * z0, A2 = d.x * d.x + d.y * d.y - k * k * d.z * d.z, B2 = o.x * d.x + o.y * d.y - k * d.z * (a0 + k * o.z), C2 = o.x * o.x + o.y * o.y - sqr(a0 + k * o.z), q = B2 * B2 - A2 * C2; if (q < 0 || std::fabs(A2) < 1e-14) continue; q = std::sqrt(q); for (int s = -1; s <= 1; s += 2) { double u = (-B2 + s * q) / A2, z = o.z + d.z * u; if (z >= z0 && z <= z1 && a0 + k * z >= 0) keep(u); } }
        if (std::fabs(d.z) > 1e-9) for (int s = 0; s < 2; s++) { double z = s ? p.L : 0, u = (z - o.z) / d.z, x = o.x + d.x * u, y = o.y + d.y * u; if (x * x + y * y <= sqr(s ? p.ph->rt : p.ph->rb)) keep(u); }
    }
    if (ok) { t = best; lp = o + d * best; } return ok;
}

} // namespace ig

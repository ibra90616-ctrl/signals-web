#include "game/site.h"
#include "sim/terrain.h"
namespace ig {

bool SiteDef::load(const std::string& n, const std::string& ground) {
    std::string txt, err; if (!fs::readText(fs::data("sitios/" + n + ".json"), txt)) { LOGW("falta el lugar %s", n.c_str()); return false; } Json j; if (!Json::parse(txt, j, &err)) { LOGE("sitios/%s.json: %s", n.c_str(), err.c_str()); return false; }
    id = j["id"].str(); for (int i = 0; i < 2; i++) name[i] = j["nombre"][i].str(); r1 = j["plano"][(size_t)0].num(100); r2 = j["plano"][1].num(250); stand = toVec3(j["apoyo"]); pit = toVec3(j["foso"]); pitYaw = j["foso"][3].num(-90) * DEG; pieces.clear();
    for (auto& k : j["piezas"].arr()) { SitePiece p; p.mesh = k[(size_t)0].str(); p.p = dvec3(k[1].num(), k[2].num(), k[3].num()); p.yaw = k[4].num() * DEG; p.role = k[5].str(); const Mesh* m = MeshLib::get().find(p.mesh); if (!m) { LOGW("%s: falta la malla %s", n.c_str(), p.mesh.c_str()); continue; } p.id = m->id; pieces.push_back(std::move(p)); }
    pads.clear(); for (auto& k : j["losas"].arr()) pads.push_back({k[(size_t)0].num(), k[1].num(), stand.z}); people.clear(); for (auto& k : j["gente"].arr()) people.push_back({k[(size_t)0].num(), k[1].num(), k[2].num() * DEG});
    soil.clear(); if (ground == "pasto") soil.push_back({4, 0, 0, 250, 420}); for (auto& k : j["suelo"].arr()) { std::string t = k[(size_t)0].str(); soil.push_back({t == "grava" ? 1 : t == "tierra" ? 2 : t == "regolito" ? 3 : 4, k[1].num(), k[2].num(), k[3].num(), k[4].num()}); } bare.clear(); for (auto& k : j["sin_pasto"].arr()) bare.push_back(vec4((float)k[(size_t)0].num(), (float)k[1].num(), (float)k[2].num(), (float)k[3].num())); return true;
}
SiteFrame siteFrame(BodyId b, double lat, double lon, double yaw, double flat1, double flat2) {
    auto& T = Terrain::get(); T.load(b); if (flat1 > 0) { struct F { BodyId b; double la, lo, r; }; static std::vector<F> hechos; bool ya = false; for (auto& k : hechos) ya |= k.b == b && std::fabs(k.la - lat) < 1e-9 && std::fabs(k.lo - lon) < 1e-9 && k.r >= flat1; if (!ya) { hechos.push_back({b, lat, lon, flat1}); T.addFlat(b, lat, lon, flat1, flat2); } } dvec3 d = geoDir(lat, lon); SiteFrame f; f.o = d * (body(b).radius + T.surfaceAlt(b, d)); dmat3 E = enuBasis(d); f.B = E * toMat3(dquat::axisAngle({0, 0, 1}, yaw)); f.q = fromMat3(f.B); return f;
}
// Huella de una malla en el suelo: celdas de 25 cm tocadas por lo que esta a menos de 35 cm del piso. z0: altura del origen de la malla. Lo que queda encerrado por paredes en una pieza chica (una casa) tambien cuenta.
namespace { struct Huella { int nx = 0, ny = 0; vec2 o; std::vector<u8> g; }; constexpr float HC = .25f; }
static const Huella& huella(const Mesh& m, float z0) {
    static std::unordered_map<u64, Huella> T; const u64 key = (u64)(u32)m.id << 32 | (u32)(i32)std::lround(z0 * 20); if (auto it = T.find(key); it != T.end()) return it->second; Huella& h = T[key]; const MeshLod& L = m.lod[0]; if (!m.lods || !L.count) return h; auto& M = MeshLib::get();
    h.nx = (int)std::ceil((m.box.hi.x - m.box.lo.x) / HC) + 5; h.ny = (int)std::ceil((m.box.hi.y - m.box.lo.y) / HC) + 5; if ((double)h.nx * h.ny > 6e6) { h.nx = h.ny = 0; return h; } h.o = vec2(m.box.lo.x - 2 * HC, m.box.lo.y - 2 * HC); h.g.assign((size_t)h.nx * h.ny, 0);
    std::vector<Vertex> v(L.verts); std::vector<u32> ix(L.count); glGetNamedBufferSubData(M.vb.id, (GLintptr)(L.baseVertex * sizeof(Vertex)), (GLsizeiptr)(v.size() * sizeof(Vertex)), v.data()); glGetNamedBufferSubData(M.ib.id, (GLintptr)(L.firstIndex * sizeof(u32)), (GLsizeiptr)(ix.size() * sizeof(u32)), ix.data());
    auto pon = [&](float x, float y) { int i = (int)std::floor((x - h.o.x) / HC), j = (int)std::floor((y - h.o.y) / HC); if (i >= 0 && j >= 0 && i < h.nx && j < h.ny) h.g[(size_t)j * h.nx + i] = 1; }; const float ALTO = .35f - z0;
    for (size_t k = 0; k + 2 < ix.size(); k += 3) {
        if (ix[k] >= v.size() || ix[k + 1] >= v.size() || ix[k + 2] >= v.size()) continue; const vec3 q[3] = {v[ix[k]].pos, v[ix[k + 1]].pos, v[ix[k + 2]].pos}; if (minv(q[0].z, minv(q[1].z, q[2].z)) > ALTO || maxv(q[0].z, maxv(q[1].z, q[2].z)) < -.3f - z0) continue;
        for (int e = 0; e < 3; e++) { vec3 a = q[e], d = q[(e + 1) % 3] - a; int n = minv(2000, 1 + (int)(std::hypot(d.x, d.y) / (HC * .8f))); for (int i = 0; i <= n; i++) { vec3 p = a + d * ((float)i / n); if (p.z <= ALTO) pon(p.x, p.y); } }
        float D = (q[1].x - q[0].x) * (q[2].y - q[0].y) - (q[2].x - q[0].x) * (q[1].y - q[0].y); if (std::fabs(D) < 1e-5f) continue; int i0 = (int)((minv(q[0].x, minv(q[1].x, q[2].x)) - h.o.x) / HC), i1 = (int)((maxv(q[0].x, maxv(q[1].x, q[2].x)) - h.o.x) / HC), j0 = (int)((minv(q[0].y, minv(q[1].y, q[2].y)) - h.o.y) / HC), j1 = (int)((maxv(q[0].y, maxv(q[1].y, q[2].y)) - h.o.y) / HC);
        for (int j = maxv(j0, 0); j <= minv(j1, h.ny - 1); j++) for (int i = maxv(i0, 0); i <= minv(i1, h.nx - 1); i++) { float x = h.o.x + (i + .5f) * HC - q[0].x, y = h.o.y + (j + .5f) * HC - q[0].y, b = (x * (q[2].y - q[0].y) - (q[2].x - q[0].x) * y) / D, c = ((q[1].x - q[0].x) * y - x * (q[1].y - q[0].y)) / D; if (b >= 0 && c >= 0 && b + c <= 1 && q[0].z + (q[1].z - q[0].z) * b + (q[2].z - q[0].z) * c <= ALTO) h.g[(size_t)j * h.nx + i] = 1; }
    }
    if ((float)h.nx * h.ny * HC * HC < 1600) { std::vector<int> c{0}; h.g[0] = 2; while (!c.empty()) { int k = c.back(), i = k % h.nx, j = k / h.nx; c.pop_back(); auto va = [&](int x, int y) { if (x < 0 || y < 0 || x >= h.nx || y >= h.ny) return; u8& z = h.g[(size_t)y * h.nx + x]; if (!z) { z = 2; c.push_back(y * h.nx + x); } }; va(i - 1, j); va(i + 1, j); va(i, j - 1); va(i, j + 1); } for (u8& z : h.g) z = z != 2; }
    return h;
}
Obra siteWorks(const SiteDef& s, const SiteFrame& f, BodyId b) {
    const double t0 = nowSeconds(); Obra o; o.b = b; o.o = f.o; o.B = f.B; o.half = minv(s.r2, s.r1 + 60); o.n = (int)std::ceil(2 * o.half / o.cell); o.tapa.assign((size_t)o.n * o.n, 0); auto pon = [&](double x, double y) { int i = (int)std::floor((x + o.half) / o.cell), j = (int)std::floor((y + o.half) / o.cell); if (i >= 0 && j >= 0 && i < o.n && j < o.n) o.tapa[(size_t)j * o.n + i] = 1; };
    for (auto& p : s.pieces) { if (p.p.z > 3 || p.p.z < -3) continue; const Huella& h = huella(MeshLib::get().at(p.id), (float)p.p.z); if (h.g.empty()) continue; double c = std::cos(p.yaw), n = std::sin(p.yaw); for (int j = 0; j < h.ny; j++) for (int i = 0; i < h.nx; i++) if (h.g[(size_t)j * h.nx + i]) { double x = h.o.x + (i + .5) * HC, y = h.o.y + (j + .5) * HC; pon(p.p.x + c * x - n * y, p.p.y + n * x + c * y); } }
    for (auto& q : s.bare) { const bool lanz = std::fabs(q.x + 3) < .01f && std::fabs(q.y + 3) < .01f && std::fabs(q.z - 3) < .01f && std::fabs(q.w - 3) < .01f; /* donde se para el cohete: un claro redondo, gastado de a poco, no un cuadrado. Los demas rectangulos son lotes enteros: manda la huella de cada malla */ if (lanz) o.suelo.push_back({2, 0, 0, 1.1, 3.6}); }
    std::vector<Obra::Suelo> cl = std::move(o.suelo); o.suelo.clear(); for (auto& g : s.soil) o.suelo.push_back({g.type, g.x, g.y, g.r1, g.r2}); for (auto& g : cl) o.suelo.push_back(g); std::stable_partition(o.suelo.begin(), o.suelo.end(), [](auto& g) { return g.type == 4; });
    size_t k = 0; for (u8 z : o.tapa) k += z; LOGI("%s: %.0f %% del suelo construido, %.0f ms", s.id.c_str(), 100. * k / maxv<size_t>(1, o.tapa.size()), (nowSeconds() - t0) * 1e3); return o;
}
bool siteTower(const SiteDef& s, const SiteFrame& f, BodyId b, const std::string& place, CatchTower& t) {
    int hay = 0; for (auto& p : s.pieces) { const int i = p.role == "captura_der" ? 0 : p.role == "captura_izq" ? 1 : -1; if (i >= 0) t.piv[i] = p.p, t.yaw0[i] = wrapPi(p.yaw), hay |= 1 << i; } if (hay != 3) return false; t.id = place; t.body = b; t.o = f.o; t.B = f.B; t.floor = s.stand.z; return true;
}
void drawSite(Renderer& R, const SiteDef& s, const SiteFrame& f, const SiteState& st, u64 key0) {
    auto& M = MeshLib::get(); size_t i = 0; for (auto& g : s.soil) R.add(GroundMark{f.at({g.x, g.y, 0}), (float)g.r1, (float)g.r2, g.type});
    for (auto& p : s.pieces) {
        double yaw = p.yaw; if (p.role == "brazo") yaw += st.arms * 1.35; else if (p.role == "brazo_tripulacion") yaw += (st.crewArm - 1) * 1.5; else if (p.role == "grua") yaw += st.crane; else if (p.role == "captura_der") yaw = wrapPi(yaw) * (1 - st.catchArm[0]); else if (p.role == "captura_izq") yaw = wrapPi(yaw) * (1 - st.catchArm[1]);
        dquat q = f.q * dquat::axisAngle({0, 0, 1}, yaw); const bool ere = p.role == "erector"; const dquat q0 = q; if (ere) q = q * dquat::axisAngle({1, 0, 0}, -st.tilt); const Mesh& me = M.at(p.id); MeshDraw d; d.mesh = p.id; d.pos = f.at(p.p); d.rot = quat(q); d.skin.wear = .5f; d.seed = (float)hash01(hash3((int)(p.p.x * 10), (int)(p.p.y * 10), (int)(p.p.z * 10))); d.key = key0 + 16 * i++; R.add(d); int kid = 0;
        for (auto& k : me.sockets) {
            if (k.name.rfind("luz", 0) == 0) {
                if (st.lamps <= 0) continue; double a = maxv((double)k.size, .15); bool faro = p.mesh == "farola"; LightDef l; l.pos = d.pos + q * dvec3(k.at(d.scale, d.dz)); l.dir = vec3(q * (dquat(k.rot) * dvec3(0, 0, 1))); l.spot = true;
                l.cosAng = a > .65 ? .72f : faro ? .5f : .2f; double kcd = a > 3 ? 900 : a > .65 ? 95 : faro ? 4.5 : 1.1 * a / .5; l.radius = (float)(a > 3 ? 150 : a > .65 ? 85 : faro ? 32 : 14); l.color = vec3(1.f, .93f, .82f) * (float)(kcd * st.lamps); R.add(l);
                if (a > 3 && st.alto > 36) { /* en una plataforma de verdad el cohete se ve entero de noche, aunque mida 110 m: cada torre tiene ademas reflectores angostos apuntados a la mitad de arriba */ const double z0 = 26; const dvec3 w = f.at(s.stand) + f.B.c[2] * ((z0 + st.alto) * .5) - l.pos; const double D = maxv(length(w), 10.), g = std::atan((st.alto - z0) * .5 / D) * 1.45 + 5 * DEG; l.dir = vec3(w * (1 / D)); l.cosAng = (float)std::cos(g); l.radius = (float)(D * 2.4); l.color = vec3(1.f, .95f, .87f) * (float)(.30 * D * D * st.lamps); R.add(l); } continue; }
            std::string n = k.name; while (!n.empty() && isdigit((unsigned char)n.back())) n.pop_back(); const Mesh* c = M.find(p.mesh + "__" + n); if (!c) continue;
            MeshDraw x = d; x.mesh = c->id; x.pos = d.pos + q * dvec3(k.at(d.scale, d.dz)); dquat r = q * dquat(k.rot); if (n == "mordaza") r = r * dquat::axisAngle({0, 1, 0}, st.clamps * 1.35); if (n == "gato") { double cs = std::cos(st.tilt), sn = std::sin(st.tilt), y = -1.6 * cs + 12.5 * sn - 4., z = 1.6 * sn + 12.5 * cs + .65; r = q0 * dquat::axisAngle({1, 0, 0}, std::atan2(-y, z)); }   // cilindro y vastago apuntan siempre uno al otro (medidas de plataformas.py: GATO_A y GATO_B)
            x.rot = quat(r); x.key = d.key + ++kid; R.add(x);
        }
    }
}

} // namespace ig

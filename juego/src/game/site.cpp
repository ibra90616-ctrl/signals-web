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
                l.cosAng = a > .65 ? .72f : faro ? .5f : .2f; double kcd = a > 3 ? 900 : a > .65 ? 95 : faro ? 4.5 : 1.1 * a / .5; l.radius = (float)(a > 3 ? 150 : a > .65 ? 85 : faro ? 32 : 14); l.color = vec3(1.f, .93f, .82f) * (float)(kcd * st.lamps); R.add(l); continue; }
            std::string n = k.name; while (!n.empty() && isdigit((unsigned char)n.back())) n.pop_back(); const Mesh* c = M.find(p.mesh + "__" + n); if (!c) continue;
            MeshDraw x = d; x.mesh = c->id; x.pos = d.pos + q * dvec3(k.at(d.scale, d.dz)); dquat r = q * dquat(k.rot); if (n == "mordaza") r = r * dquat::axisAngle({0, 1, 0}, st.clamps * 1.35); if (n == "gato") { double cs = std::cos(st.tilt), sn = std::sin(st.tilt), y = -1.6 * cs + 12.5 * sn - 4., z = 1.6 * sn + 12.5 * cs + .65; r = q0 * dquat::axisAngle({1, 0, 0}, std::atan2(-y, z)); }   // cilindro y vastago apuntan siempre uno al otro (medidas de plataformas.py: GATO_A y GATO_B)
            x.rot = quat(r); x.key = d.key + ++kid; R.add(x);
        }
    }
}

} // namespace ig

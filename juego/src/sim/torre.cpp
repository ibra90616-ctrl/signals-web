#include "sim/world.h"

namespace ig {

static const dvec3 ZZ(0, 0, 1);
dvec3 zapata(const VPart& p, int lado) { return {.721 * p.D, .136 * p.D * lado, -.177 * p.L}; }   // medida en la malla de pasador_captura
Pines pines(const Vessel& v) {
    Pines P; double far = 0; for (auto& p : v.parts) if (p.is(PT::CatchPin) && !p.dead && !p.shield) { const dvec3 x = p.at3(zapata(p, 0)); P.c += x; P.n++; const double r = std::hypot(x.x, x.y); if (r > far + .01) far = r, P.ax = dvec3(x.x, x.y, 0) / maxv(r, 1e-6); } if (P.n) P.c = P.c / P.n; P.r = far; return P;
}
double casco(const Vessel& v, double z) {
    double m = 0; for (auto& p : v.parts) { if (p.ph.lateral || p.onSide || p.shield || p.at.kind == AK::Inside || p.is(PT::Engine)) continue; const double l = rotInv(p.rot, dvec3(0, 0, z) - p.pos).z; if (l >= 0 && l <= p.L) m = maxv(m, radiusAt(*p.def, p.ph, l)); } return m;
}
double CatchTower::aprieta(const Vessel& v, const dquat& rot, int i, dvec3* pt, dvec3* n) const {
    const dvec3 O = local(rotInv(rot, v.origin())), k = tmul(B, rotInv(rot, v.nose())); if (std::fabs(k.z) < .5) return -1e9; const double zb = piv[i].z + 1.1, s = (zb - O.z) / k.z, R = casco(v, s); if (R <= 0) return -1e9; const dvec3 A = O + k * s, a = enBrazo(i, A); if (a.x < 9 || a.x > 25.5) return -1e9;
    const double lado = i == 0 ? 1 : -1, y = yaw(i); const dvec3 m = dvec3(-std::sin(y), std::cos(y), 0) * lado; if (pt) *pt = A - m * R; if (n) *n = m; return R + goma - lado * a.y;
}
void CatchTower::solids(Collider out[4]) const {
    for (int i = 0; i < 2; i++) { const dmat3 K = B * toMat3(dquat::axisAngle(ZZ, yaw(i))); const dvec3 P = at(piv[i]); out[2 * i].B = out[2 * i + 1].B = K; out[2 * i].c = P + K * dvec3(4.5, 0, -.15); out[2 * i].h = {4.5, 1.2, 2.05}; out[2 * i + 1].c = P + K * dvec3(16.5, 0, .575); out[2 * i + 1].h = {7.5, goma, 2.175}; out[2 * i].mu = out[2 * i + 1].mu = .5; }
}
bool CatchTower::fromSite(const Json& j) {
    int hay = 0; for (auto& k : j["piezas"].arr()) { const std::string r = k[5].str(); const int i = r == "captura_der" ? 0 : r == "captura_izq" ? 1 : -1; if (i < 0) continue; piv[i] = dvec3(k[1].num(), k[2].num(), k[3].num()); yaw0[i] = wrapPi(k[4].num() * DEG); hay |= 1 << i; } if (j["apoyo"].isArr()) floor = j["apoyo"][2].num(floor); if (hay != 3) return false; id = j["id"].str(); return true;
}
bool loadTower(const std::string& place, CatchTower& t) {
    std::string s; Json j; if (!fs::readText(fs::data("lugares.json"), s) || !Json::parse(s, j)) return false;
    for (auto& k : j["lugares"].arr()) { if (k["id"].str() != place || k["sitio"].str().empty()) continue; std::string s2; Json d; if (!fs::readText(fs::data("sitios/" + k["sitio"].str() + ".json"), s2) || !Json::parse(s2, d) || !t.fromSite(d)) return false;
        const double la = k["lat"].num() * DEG, lo = k["lon"].num() * DEG; t.id = place; t.body = (BodyId)k["cuerpo"].i(1); Terrain& T = Terrain::get(); T.load(t.body); const dvec3 u = geoDir(la, lo); if (T.flatMask(t.body, u) < .999) T.addFlat(t.body, la, lo, d["plano"][(size_t)0].num(100), d["plano"][1].num(250)); t.o = u * (ig::body(t.body).radius + T.surfaceAlt(t.body, u)); t.B = enuBasis(u) * toMat3(dquat::axisAngle(ZZ, k["rumbo"].num(0) * DEG)); return true; }
    return false;
}

// ---------- Brazos ----------
CatchTower* World::tower(const std::string& id) { for (auto& t : towers) if (t.id == id) return &t; return nullptr; }
void World::addTower(const CatchTower& t) { if (CatchTower* k = tower(t.id)) { CatchTower n = t; for (int i = 0; i < 2; i++) n.arm[i] = k->arm[i], n.av[i] = k->av[i]; n.close = k->close; n.who = k->who; *k = n; } else towers.push_back(t); }
// Se cierran solos cuando una nave parada, con pasadores a los dos lados, baja despacio y centrada por encima del riel, con tiempo de llegar antes que ella; la siguen mientras baja y no se abren hasta que se va.
void World::torres(double h) {
    for (auto& T : towers) {
        const dquat Q = bodyRot(T.body, t); const dvec3 S = T.spot(), om = bodyOmega(T.body, t); Vessel* c = nullptr; double cz = 1e9; bool cuelga = false; dvec3 pin[2];
        for (auto& vp : vessels) {
            Vessel& v = *vp; if (v.body != T.body || v.parts.empty() || v.held || length(rotInv(Q, v.r) - T.at(S)) > v.radius + 60) continue; const Pines P = pines(v); if (P.n < 2) continue; const dvec3 w0 = v.worldAt(P.c), X = T.local(rotInv(Q, w0)) - S, V = tmul(T.B, rotInv(Q, v.velAt(P.c) - cross(om, w0))); const double up = dot(tmul(T.B, rotInv(Q, v.nose())), ZZ); if (up < .94) continue;
            const bool mia = T.who == v.id, cu = v.nTouch + (int)v.rest > 0 && std::fabs(X.z) < .7 && std::fabs(X.x) < 7.5 && T.arm[0] > .5; const bool entra = X.z > 0 && V.z > -7 && ((X.z < clampv(-V.z * 7, 6., 22.) && V.z < -.12 && std::fabs(X.x) < 4.5 && std::fabs(X.y) < 1.6 && std::hypot(V.x, V.y) < 1.6) || (X.z < 6 && std::fabs(V.z) < .5 && std::hypot(X.x, X.y) < 1.2 && std::hypot(V.x, V.y) < .5)) /* o la espera quieta justo arriba */, sigue = mia && X.z > -1 && X.z < 30 && std::fabs(X.x) < 7.5 && std::fabs(X.y) < 3 && V.z < 1.5;
            if (!cu && !entra && !sigue) continue; if (X.z >= cz) continue; cz = X.z; c = &v; cuelga = cu;
        }
        T.close = c != nullptr; T.who = c ? c->id : 0; double meta[2] = {0, 0};
        if (c) { double y[2] = {1e9, -1e9}; for (auto& p : c->parts) if (p.is(PT::CatchPin) && !p.dead && !p.shield) { const dvec3 x = T.local(rotInv(Q, c->worldAt(p.at3(zapata(p, 0))))); if (x.y < y[0]) y[0] = x.y, pin[0] = x; if (x.y > y[1]) y[1] = x.y, pin[1] = x; } for (int i = 0; i < 2; i++) meta[i] = clampv(1 - std::atan2(pin[i].y - T.piv[i].y, maxv(1., pin[i].x - T.piv[i].x)) / T.yaw0[i], .7, 1.4); }   // el riel queda justo debajo de la zapata
        for (int i = 0; i < 2; i++) {
            if (cuelga) { T.av[i] = 0; continue; } const double vd = clampv((meta[i] - T.arm[i]) * 1.8, -.22, .22); T.av[i] += clampv(vd - T.av[i], -.2 * h, .2 * h); const double a0 = T.arm[i]; T.arm[i] = clampv(a0 + T.av[i] * h, 0., 1.45);
            if (c && T.av[i] > 0) if (const double e = T.aprieta(*c, Q, i); e > .12) { T.arm[i] = a0; T.av[i] = 0; if (e > .3) T.arm[i] = maxv(0., a0 - .22 * h); }   // la goma ya aprieta: ahi se queda, y si la nave empuja mucho, cede
        }
    }
}

} // namespace ig

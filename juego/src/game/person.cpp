#include "game/person.h"
namespace ig {

static const dvec3 X(1, 0, 0), Y(0, 1, 0), Z(0, 0, 1);
// Huesos: malla "<modelo>__<n>" colgada del enganche del mismo nombre en la malla de su padre.
struct Bone { const char* n; int parent; int side; };
static const Bone BONES[15] = {{"", -1, 0}, {"torso", 0, 0}, {"cabeza", 1, 0}, {"brazo_i", 1, 0}, {"brazo_d", 1, 1}, {"antebrazo_i", 3, 0}, {"antebrazo_d", 4, 1}, {"mano_i", 5, 0}, {"mano_d", 6, 1}, {"muslo_i", 0, 0}, {"muslo_d", 0, 1}, {"pierna_i", 9, 0}, {"pierna_d", 10, 1}, {"pie_i", 11, 0}, {"pie_d", 12, 1}};
struct Rig { bool ok = false; const Mesh* m[15]{}; dvec3 off[15]; dquat rest[15]; double sole = 0, eyes = 1.62, legL = .9; };
static const Rig& rig(const char* model) {
    static std::unordered_map<std::string, Rig> all; auto it = all.find(model); if (it != all.end()) return it->second; Rig r; auto& M = MeshLib::get(); std::string n = model; r.m[0] = M.find(n); r.ok = r.m[0] != nullptr;
    for (int i = 1; i < 15 && r.ok; i++) { r.m[i] = M.find(n + "__" + BONES[i].n); const Mesh* p = r.m[BONES[i].parent]; const Socket* s = p ? p->socket(BONES[i].n) : nullptr; if (!r.m[i] || !s) { LOGW("persona %s: falta %s", model, BONES[i].n); r.ok = false; break; } r.off[i] = dvec3(s->pos); r.rest[i] = dquat(s->rot); }
    if (r.ok) { r.sole = -r.m[13]->box.lo.z; r.legL = -(r.off[9].z + r.off[11].z + r.off[13].z) + r.sole; const Socket* e = r.m[2]->socket("ojos"); r.eyes = r.legL + r.off[1].z + r.off[2].z + (e ? e->pos.z : .1f); } return all.emplace(n, r).first->second;
}
double personHeight(const char* m) { auto& r = rig(m); return r.ok ? r.eyes : 0; }
PersonPose PersonPose::mix(const PersonPose& a, const PersonPose& b, double k) {
    PersonPose r; auto l = [&](double x, double y) { return x + (y - x) * k; }; r.lean = l(a.lean, b.lean); r.side = l(a.side, b.side); r.twist = l(a.twist, b.twist); r.headYaw = l(a.headYaw, b.headYaw); r.headPitch = l(a.headPitch, b.headPitch);
    for (int i = 0; i < 2; i++) { r.hip[i] = l(a.hip[i], b.hip[i]); r.hipAb[i] = l(a.hipAb[i], b.hipAb[i]); r.knee[i] = l(a.knee[i], b.knee[i]); r.ankle[i] = l(a.ankle[i], b.ankle[i]); r.arm[i] = l(a.arm[i], b.arm[i]); r.armAb[i] = l(a.armAb[i], b.armAb[i]); r.elbow[i] = l(a.elbow[i], b.elbow[i]); r.wrist[i] = l(a.wrist[i], b.wrist[i]); }
    r.rise = std::isnan(a.rise) && std::isnan(b.rise) ? NAN : l(std::isnan(a.rise) ? b.rise : a.rise, std::isnan(b.rise) ? a.rise : b.rise); return r;
}
PersonPose poseStand(double t) { PersonPose p; double b = std::sin(t * 1.5); p.lean = .015 + .008 * b; p.headYaw = .12 * std::sin(t * .31) + .05 * std::sin(t * .83); p.headPitch = .02 * std::sin(t * .47); p.side = .012 * std::sin(t * .37); for (int i = 0; i < 2; i++) { p.arm[i] = .03 + .012 * b; p.elbow[i] = .2 + .015 * b; p.hipAb[i] = .045; p.knee[i] = .03; } return p; }
// Hablar con las manos: una serie de gestos al azar (siempre los mismos para la misma persona y el mismo momento), con el golpe de cada frase en el antebrazo y en la cabeza.
PersonPose poseTalk(double t, double k, u32 sd) {
    struct G { double arm[2], ab[2], el[2], wr[2], lean, tw, hy, hp; }; static const G GS[7] = {{{0, 0}, {0, 0}, {0, 0}, {0, 0}, 0, 0, 0, 0}, {{0, .40}, {0, .13}, {0, 1.22}, {0, .12}, .02, .07, -.04, .02}, {{.34, .37}, {.17, .17}, {1.10, 1.16}, {.10, .10}, .03, 0, 0, .03}, {{.46, 0}, {.10, 0}, {1.02, 0}, {.14, 0}, .02, -.08, .05, .01}, {{0, .26}, {0, -.02}, {0, 1.92}, {0, .10}, -.01, .04, -.03, -.02}, {{.12, .52}, {.05, .22}, {.30, .86}, {0, .20}, .04, .10, -.06, .03}, {{.05, .05}, {.03, .03}, {.12, .12}, {0, 0}, -.01, 0, .07, -.03}};
    PersonPose p = poseStand(t); const double T = 1.75, q = t / T + (sd % 97) * .37; const int i = (int)std::floor(q); const double f = q - i, w = smoothstep(0., .42, f); auto cual = [&](int n) { return GS[hash3(n, (int)(sd & 0xffff), 71) % 7]; }; const G a = cual(i - 1), b = cual(i); auto m = [&](double x, double y) { return (x + (y - x) * w) * k; }; const double g1 = std::sin(t * 7.1) * k, g2 = std::sin(t * 4.3 + 1.1) * k;
    for (int s = 0; s < 2; s++) { p.arm[s] += m(a.arm[s], b.arm[s]) + .02 * g2 * (s ? 1 : -1); const double e = m(a.el[s], b.el[s]); p.elbow[s] += e + .055 * g1 * minv(1., e); p.armAb[s] += m(a.ab[s], b.ab[s]); p.wrist[s] += m(a.wr[s], b.wr[s]) + .05 * g2 * minv(1., e); }
    p.lean += m(a.lean, b.lean); p.twist += m(a.tw, b.tw); p.headYaw = p.headYaw * (1 - .7 * k) + m(a.hy, b.hy) + .03 * g2; p.headPitch += m(a.hp, b.hp) + .028 * std::sin(t * 5.3) * k + .016 * g1; return p;
}
double stepLength(double v, double g) { double e = .42 + .24 * v; return g < 5 ? maxv(e, v * lerp(.95, .5, clampv((g - 1.6) / 3., 0., 1.))) : e; }
PersonPose poseWalk(double ph, double v, double g, bool suit) {
    PersonPose p; double run = smoothstep(1.9, 3.4, v), a = clampv(.20 + .17 * v, 0., .78) * (suit ? .8 : 1), lope = g < 5 ? smoothstep(.8, 1.8, v) : 0; p.lean = .03 + .05 * minv(v, 5.) + (suit ? .05 : 0) + .10 * lope; p.twist = .09 * minv(v, 2.5) / 2 * std::sin(ph * TAU); p.side = .025 * std::cos(ph * TAU);
    for (int i = 0; i < 2; i++) {
        double q = ph * TAU + (i ? PI : 0), s = std::sin(q), c = std::cos(q), sw = maxv(0., c); p.hip[i] = a * s + .08 + .12 * run; p.knee[i] = .10 + (.55 + .75 * run) * sw * sw * minv(1., v) + .28 * run + .12 * lope; double sole = p.hip[i] - p.knee[i]; p.ankle[i] = -sole * (1 - .55 * maxv(0., -s) * minv(1., v)) + .10 * maxv(0., s) * (1 - run);
        double qa = q + PI; p.arm[i] = (.55 * a + .25 * run) * std::sin(qa) * (suit ? .6 : 1) + .04 + .25 * lope; p.elbow[i] = .25 + 1.15 * run + .12 * maxv(0., std::sin(qa)) + (suit ? .3 : 0) + .4 * lope; p.armAb[i] = .10 + (suit ? .14 : 0) + .08 * run; p.hipAb[i] = suit ? .06 : .03;
    }
    p.headPitch = p.lean * .7; return p;
}
PersonPose poseJump(double vz) { PersonPose p; double u = clampv(vz / 2.5, -1., 1.); p.lean = .10; for (int i = 0; i < 2; i++) { p.hip[i] = .30 - .15 * u + (i ? .12 : 0); p.knee[i] = .55 - .30 * u + (i ? .2 : 0); p.ankle[i] = -.35 * u; p.arm[i] = .35 + .25 * u; p.armAb[i] = .35; p.elbow[i] = .7; p.hipAb[i] = .06; } return p; }
PersonPose poseFloat(double t, const dvec3& k) { PersonPose p; p.lean = .10 + .10 * k.y; p.headPitch = .04 + .03 * std::sin(t * .4); p.headYaw = .10 * std::sin(t * .23); for (int i = 0; i < 2; i++) { double w = std::sin(t * .55 + i * 1.7); p.hip[i] = .42 + .05 * w - .18 * k.y; p.knee[i] = .72 + .06 * w + .15 * k.y; p.ankle[i] = -.35; p.hipAb[i] = .10; p.arm[i] = .62 + .05 * w; p.armAb[i] = .30 + .04 * w; p.elbow[i] = 1.05 + .06 * w; p.wrist[i] = .1; } p.rise = 0; return p; }
PersonPose poseSit() { PersonPose p; p.lean = -.12; for (int i = 0; i < 2; i++) { p.hip[i] = 1.45; p.knee[i] = 1.35; p.hipAb[i] = .08; p.arm[i] = .55; p.elbow[i] = .95; p.armAb[i] = .14; } p.rise = 0; return p; }
bool personMeshes(std::vector<MeshDraw>& out, const char* model, const dvec3& feet, const dquat& q0, const PersonPose& s, u64 key, bool head, float wear, double size) {
    const Rig& r = rig(model); if (!r.ok) return false; dvec3 P[15]; dquat Q[15]; auto rx = [](double a) { return dquat::axisAngle(X, a); }; auto ry = [](double a) { return dquat::axisAngle(Y, a); };
    Q[0] = dquat::axisAngle(Z, s.twist * .5) * ry(s.side); P[0] = dvec3(0);
    for (int i = 1; i < 15; i++) {
        const Bone& b = BONES[i]; int k = b.side; double o = k ? -1 : 1; dquat j; switch (i) { case 1: j = dquat::axisAngle(Z, -s.twist) * ry(-s.side * 1.5) * rx(-s.lean); break; case 2: j = dquat::axisAngle(Z, s.twist * .5 - s.headYaw) * rx(s.headPitch); break; case 3: case 4: j = rx(s.arm[k]) * ry(o * s.armAb[k]); break; case 5: case 6: j = rx(s.elbow[k]); break; case 7: case 8: j = rx(s.wrist[k]); break; case 9: case 10: j = rx(s.hip[k]) * ry(o * s.hipAb[k]); break; case 11: case 12: j = rx(-s.knee[k]); break; default: j = ry(-o * s.hipAb[k]) * rx(s.ankle[k]); }
        Q[i] = (i == 7 || i == 8) && s.puno[k] ? s.mano[k] : Q[b.parent] * r.rest[i] * j; P[i] = P[b.parent] + Q[b.parent] * r.off[i];
    }
    double up = s.rise; if (std::isnan(up)) { up = -1e9; for (int i = 13; i < 15; i++) { const AABB& bx = r.m[i]->box; for (int c = 0; c < 4; c++) { dvec3 v = P[i] + Q[i] * dvec3(c & 1 ? bx.hi.x : bx.lo.x, c & 2 ? bx.hi.y : bx.lo.y, bx.lo.z); up = maxv(up, -v.z); } } }
    for (int i = 0; i < 15; i++) { if (i == 2 && !head) continue; MeshDraw d; d.mesh = r.m[i]->id; if ((i == 7 || i == 8) && s.puno[i - 7]) if (const Mesh* g = MeshLib::get().find(std::string(model) + (i == 8 ? "__puno_d" : "__puno_i"))) d.mesh = g->id; d.pos = feet + q0 * ((P[i] + dvec3(0, 0, up)) * size); d.rot = quat(q0 * Q[i]); d.scale = (float)size; d.skin.wear = wear; d.seed = (float)hash01(key); d.key = key + (u64)i; out.push_back(d); const std::string gl = r.m[i]->name + "__visor"; if (i == 2) if (const Mesh* g = MeshLib::get().find(gl)) { d.mesh = g->id; d.key = key + 15; out.push_back(d); } }
    return true;
}
dvec3 personHip(const char* model) { const Rig& r = rig(model); return r.ok ? dvec3(0, 0, r.eyes - r.legL) : dvec3(0, 0, .72); }
static void dobla(const Rig& r, PersonPose& s, const dvec3 en[2], const bool va[2], double mas, dvec3* ante = nullptr) { // dos huesos: el codo sale de la distancia y el hombro de la direccion, sin buscar nada. mas: cuanto pasa de la muneca lo que tiene que llegar; ante: hacia donde queda apuntando cada antebrazo
    const dquat Q0 = dquat::axisAngle(Z, s.twist * .5) * dquat::axisAngle(Y, s.side), Q1 = Q0 * r.rest[1] * (dquat::axisAngle(Z, -s.twist) * dquat::axisAngle(Y, -s.side * 1.5) * dquat::axisAngle(X, -s.lean)); const dvec3 P1 = Q0 * r.off[1];
    for (int k = 0; k < 2; k++) { if (!va[k]) continue; const double La = length(r.off[5 + k]), Lb = length(r.off[7 + k]) + mas, o = k ? -1 : 1; const dvec3 t = rotInv(Q1 * r.rest[3 + k], en[k] - (P1 + Q1 * r.off[3 + k])); const double D = clampv(length(t), std::fabs(La - Lb) + .02, La + Lb - .004), e = PI - std::acos(clampv((La * La + Lb * Lb - D * D) / (2 * La * Lb), -1., 1.)); const double hy = Lb * std::sin(e), hz = -La - Lb * std::cos(e); const dvec3 u = t * (D / maxv(length(t), 1e-6)); const double si = clampv(u.x / hz, -.98, .98), th = std::asin(si), z2 = hz * std::cos(th); s.elbow[k] = e; s.armAb[k] = o * th; s.arm[k] = std::atan2(u.z, u.y) - std::atan2(z2, hy); s.arm[k] = std::remainder(s.arm[k], TAU); s.wrist[k] = .15; if (ante) ante[k] = Q1 * r.rest[3 + k] * dquat::axisAngle(X, s.arm[k]) * dquat::axisAngle(Y, o * s.armAb[k]) * r.rest[5 + k] * dquat::axisAngle(X, e) * dvec3(0, 0, -1); }
}
void manosEn(const char* model, PersonPose& s, const dvec3 en[2], const bool va[2]) { const Rig& r = rig(model); if (r.ok) dobla(r, s, en, va, .07); }
void agarra(const char* model, PersonPose& s, const dvec3 en[2], const dvec3 al[2], const bool va[2]) { // la mano se alinea con el aro y, girando alrededor de el, con el antebrazo; como eso mueve la muneca, se repite unas veces
    const Rig& r = rig(model); if (!r.ok) return; dvec3 f[2] = {dvec3(0, 1, 0), dvec3(0, 1, 0)}, m[2]; for (int it = 0; it < 5; it++) { for (int k = 0; k < 2; k++) if (va[k]) { dvec3 y = normalize(al[k]), z = y * dot(f[k], y) - f[k]; z = length(z) > .05 ? normalize(z) : normalize(cross(y, dvec3(k ? -1 : 1, 0, 0))); { const double t = clampv(std::asin(clampv(dot(f[k], y), -1., 1.)) * .5, -.17, .17); const dvec3 y0 = y; y = y0 * std::cos(t) + z * std::sin(t); z = z * std::cos(t) - y0 * std::sin(t); } /* el aro cruza la palma un poco al sesgo: la muneca se dobla menos */ const Mesh* p = MeshLib::get().find(std::string(model) + (k ? "__puno_d" : "__puno_i")); const Socket* a = p ? p->socket("agarre") : nullptr; dmat3 B; B.c[0] = cross(y, z); B.c[1] = y; B.c[2] = z; s.puno[k] = true; s.mano[k] = fromMat3(B); m[k] = en[k] - s.mano[k] * (a ? dvec3(a->pos) : dvec3(k ? -.033 : .033, .002, -.08)); } dobla(r, s, m, va, 0, f); } }
bool drawPerson(Renderer& R, const char* model, const dvec3& feet, const dquat& q, const PersonPose& s, u64 key, bool head, float wear, double size) { std::vector<MeshDraw> v; if (!personMeshes(v, model, feet, q, s, key, head, wear, size)) return false; const bool pisa = std::isnan(s.rise);
    if (pisa) R.tapa(feet, quat(q), {0, 0, (float)(.88 * size)}, vec3(.18f, .12f, .76f) * (float)size, 1.3f, .85f, .34f); // lo que le tapa del cielo al piso: el cuerpo y cada pie
    for (auto& d : v) { R.add(d); if (pisa && (d.key == key + 13 || d.key == key + 14)) { const AABB& b = MeshLib::get().at(d.mesh).box; const vec3 h = vec3((b.hi - b.lo) * .5f) * (float)size; R.tapa(d.pos, d.rot, vec3((b.hi + b.lo) * .5f) * (float)size, {h.x * .85f, h.y * .92f, minv(h.z, .06f) * .8f}, .95f, .20f, .16f); } } return true; }

} // namespace ig

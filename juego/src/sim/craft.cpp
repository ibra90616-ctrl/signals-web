#include "sim/craft.h"

namespace ig {

bool isShell(const PartDef& d) { return d.type == PT::Interstage || d.type == PT::Skirt || d.type == PT::Fairing || (d.type == PT::Decoupler && !d.x["radial"].b() && d.level >= 3) || d.x["cascara"].b(); }
bool separates(const PartDef& d) { return d.type == PT::Decoupler || d.type == PT::Clamp || d.type == PT::Launcher; }
bool sideAxial(const PartDef& d) { return d.rad == 0 || d.type == PT::Pressurant || d.type == PT::Tank || d.id == "celda_combustible"; }

std::vector<Node> partNodes(const CraftPart& p) {
    std::vector<Node> n; const PartDef& d = *p.def; const double R = p.D / 2;
    n.push_back({{0, 0, 0}, {}, d.type == PT::Bottle || d.type == PT::WaterCoupler ? .034 : p.D, NK::Bottom, d.stack() && d.type != PT::WaterNozzle && d.type != PT::Launcher && !d.x["nariz"].b()});
    double dt = d.cone() ? p.ph.rt * 2 : d.type == PT::Capsule ? p.ph.rt * 2 : d.type == PT::WaterCoupler ? .034 : p.D;
    bool top = d.stack() && d.type != PT::Nose && d.type != PT::Fairing && d.type != PT::Spike && d.type != PT::Escape && !(d.type == PT::Capsule && d.shape == Shape::Ogive) && d.type != PT::Cargo;
    if (d.type == PT::Cargo) top = true;
    n.push_back({{0, 0, p.L}, {}, dt, NK::Top, top});
    if (d.type == PT::EnginePlate) { int k = clampv(p.cfg.nc > 0 ? p.cfg.nc : 1, 1, 61); double e = p.D2 > 0 ? p.D2 : p.D * .3; for (auto& s : engineSlots(k, R, e)) n.push_back({{s.x, s.y, 0}, {}, e, NK::Slot, true}); }
    else if (d.x["porta"].b()) n.push_back({{0, 0, -p.D * .12}, {}, p.D, NK::Inside, true});
    else if (d.x["seis"].b()) for (int i = 0; i < 4; i++) { double a = i * PI / 2; n.push_back({{R * std::cos(a), R * std::sin(a), p.L / 2}, dquat::axisAngle({0, 0, 1}, a) * dquat::axisAngle({0, 1, 0}, PI / 2), p.D, NK::Top, true}); }
    else if (d.x["caras"].size() > 0) { double kd = p.D / d.d[2], kl = p.L / d.l[2]; for (auto& c : d.x["caras"].arr()) { double a = c[1].num() * DEG, r = c[2].num() * kd; n.push_back({{r * std::cos(a), r * std::sin(a), c[(size_t)0].num() * kl}, dquat::axisAngle({0, 0, 1}, a) * dquat::axisAngle({0, 1, 0}, PI / 2), c[3].num() * kd, NK::Top, true}); } }   // puertos laterales: [altura, azimut, radio, diametro]
    else if (d.x["radial"].b() || d.x["pilon"].b()) n.push_back({{p.ph.depth, 0, 0}, {}, p.D, NK::Face, true});
    return n;
}

int Craft::index(int uid) const { for (size_t i = 0; i < parts.size(); i++) if (parts[i].uid == uid) return (int)i; return -1; }
std::vector<int> Craft::kids(int i) const { std::vector<int> v; for (size_t k = 0; k < parts.size(); k++) if (parts[k].parent == i) v.push_back((int)k); return v; }
std::vector<int> Craft::subtree(int i) const { std::vector<int> v{i}; for (size_t a = 0; a < v.size(); a++) for (size_t k = 0; k < parts.size(); k++) if (parts[k].parent == v[a]) v.push_back((int)k); return v; }
int Craft::add(const std::string& id, int parent, const Attach& at, double D, double L, double D2) {
    const PartDef* d = Catalog::get().find(id); if (!d) { LOGW("no existe la pieza %s", id.c_str()); return -1; } CraftPart p; p.def = d; p.uid = nextUid++; p.parent = parent; p.at = at; if (parent < 0) p.at.kind = AK::Root;
    p.D = D > 0 ? D : d->d[2]; p.L = L > 0 ? L : d->l[2]; p.D2 = D2 > 0 ? D2 : d->cone() ? d->d2 * p.D / d->d[2] : 0; if (d->type == PT::Tank || d->type == PT::Engine) { p.cfg.prop = d->type == PT::Tank && d->x["prop"].type() != Json::Str ? (int)P_RP1LOX : -1; } if (d->type == PT::EnginePlate) p.cfg.nc = 1;
    p.ph = partPhys(*d, p.D, p.L, p.D2, p.cfg); parts.push_back(p); return (int)parts.size() - 1;
}
int Craft::stack(const std::string& id, int parent, bool below, double D, double L, double D2) { Attach a; a.kind = parent < 0 ? AK::Root : AK::Stack; a.pn = below ? 0 : 1; a.cn = below ? 1 : 0; return add(id, parent, a, D, L, D2); }
std::vector<int> Craft::ring(const std::string& id, int parent, int n, double z, double az0, double D, double L) { std::vector<int> v; int s = n > 1 ? nextSym++ : 0; for (int i = 0; i < n; i++) { Attach a; a.kind = AK::Surface; a.z = z; a.az = az0 + TAU * i / n; int k = add(id, parent, a, D, L); if (k >= 0) parts[(size_t)k].sym = s; v.push_back(k); } return v; }
void Craft::remove(int i) {
    if (i < 0 || i >= (int)parts.size()) return; std::vector<int> s = subtree(i), map(parts.size(), 0); for (int k : s) map[(size_t)k] = -1; std::vector<CraftPart> o; for (size_t k = 0; k < parts.size(); k++) if (map[k] >= 0) { map[k] = (int)o.size(); o.push_back(parts[k]); } for (auto& p : o) if (p.parent >= 0) p.parent = map[(size_t)p.parent]; parts.swap(o); for (auto& p : parts) if (p.target >= 0 && index(p.target) < 0) p.target = -1;
}

void Craft::layout() {
    // Se recorre de padres a hijos sin depender del orden en que esten guardadas.
    std::vector<char> done(parts.size(), 0); std::vector<int> q; for (size_t i = 0; i < parts.size(); i++) { auto& p = parts[i]; p.ph = partPhys(*p.def, p.D, p.L, p.D2, p.cfg); if (p.parent < 0) { p.pos = p.at.off; p.rot = p.at.turn; done[i] = 1; q.push_back((int)i); } }
    const dvec3 X(1, 0, 0), Y(0, 1, 0), Z(0, 0, 1);
    for (size_t a = 0; a < q.size(); a++) for (size_t i = 0; i < parts.size(); i++) {
        auto& c = parts[i]; if (done[i] || c.parent != q[a]) continue; const CraftPart& P = parts[(size_t)q[a]]; done[i] = 1; q.push_back((int)i); const Attach& t = c.at; auto N = partNodes(P);
        if (t.kind == AK::Stack) {
            const Node& n = N[(size_t)clampv(t.pn, 0, (int)N.size() - 1)]; bool up = n.kind == NK::Top, flip = up ? t.cn == 1 : t.cn == 0; c.rot = P.rot * n.rot * dquat::axisAngle(Z, t.twist); if (flip) c.rot = c.rot * dquat::axisAngle(X, PI); c.rot = normalize(c.rot * t.turn);
            c.pos = P.pos + P.rot * (n.pos + t.off) - c.rot * dvec3(0, 0, t.cn == 1 ? c.L : 0);
        } else if (t.kind == AK::Inside) { const Node& n = N[(size_t)clampv(t.pn, 0, (int)N.size() - 1)]; c.rot = normalize(P.rot * n.rot * dquat::axisAngle(Z, t.twist) * t.turn); c.pos = P.pos + P.rot * (n.pos + t.off); }
        else if (t.kind == AK::Side) { const Node& n = N[(size_t)clampv(t.pn, 0, (int)N.size() - 1)]; c.rot = normalize(P.rot * n.rot * dquat::axisAngle(Z, t.twist) * t.turn); double rc = c.ph.lateral ? 0 : maxv(c.ph.rb, c.ph.rt); c.pos = P.pos + P.rot * (n.pos + X * rc + t.off) - c.rot * dvec3(0, 0, t.frac * c.L); }
        else { // contra la piel del padre
            double z = P.ph.lateral ? t.z : clampv(t.z, 0., P.L), R = P.ph.lateral ? P.ph.depth * .92 : radiusAt(*P.def, P.ph, z), e = P.L * .01, sl = P.ph.lateral ? 0 : std::atan2(radiusAt(*P.def, P.ph, maxv(0., z - e)) - radiusAt(*P.def, P.ph, minv(P.L, z + e)), minv(P.L, z + e) - maxv(0., z - e));
            double az = P.ph.lateral ? 0 : t.az; dquat r = P.rot * dquat::axisAngle(Z, az); dvec3 s = P.pos + P.rot * (dvec3(R * std::cos(az), R * std::sin(az), z) + t.off);
            if (losetas(*c.def) && !P.ph.lateral) { // forran la piel: comparten el eje con la pieza que las lleva y miran para el lado donde se las puso; las de punta toman la medida de la nariz
                const bool pu = c.def->x["punta"].b() && P.def->type == PT::Nose; c.D = clampv(pu ? P.D : 2 * maxv(P.ph.rb, P.ph.rt), c.def->d[0], c.def->d[1]); if (pu) c.L = P.L; c.ph = partPhys(*c.def, c.D, c.L, c.D2, c.cfg); c.rot = r * dquat::axisAngle(Z, PI / 2 + t.twist); c.pos = P.pos + P.rot * (dvec3(0, 0, pu ? 0 : z - c.L / 2) + t.off); }
            else if (c.def->rad == 1) { c.rot = r * dquat::axisAngle(Y, -sl) * dquat::axisAngle(X, t.twist + c.cfg.angle); c.pos = s; } else if (!sideAxial(*c.def)) { c.rot = r * dquat::axisAngle(Y, PI / 2 - sl) * dquat::axisAngle(Z, t.twist); c.pos = s; } else { c.rot = r * dquat::axisAngle(Z, t.twist); c.pos = s + r * X * maxv(c.ph.rb, c.ph.rt) - c.rot * dvec3(0, 0, t.frac * c.L); }
            c.rot = normalize(c.rot * t.turn);
        }
    }
    for (auto& p : parts) if (p.def->type == PT::Strut || p.def->type == PT::Feed) { int k = p.target >= 0 ? index(p.target) : -1; if (k < 0) continue; const auto& T = parts[(size_t)k]; dvec3 b = T.pos + T.rot * p.tpos - p.pos; double l = length(b); if (l < 1e-3) continue; dvec3 x = b / l, z = p.rot * Z; z = z - x * dot(z, x); if (length2(z) < 1e-6) z = anyPerp(x); z = normalize(z); p.rot = fromMat3(dmat3(x, cross(z, x), z)); p.L = l; p.ph = partPhys(*p.def, p.D, p.L, 0, p.cfg); }
}

int Craft::stages() const { int m = 0; for (auto& p : parts) m = maxv(m, p.stage); return m; }
void Craft::autoStage() {
    size_t n = parts.size(); for (auto& p : parts) p.stage = 0; if (!n) return;
    // en los cohetes de modelismo dos etapas van unidas con un acople de tubos: el motor de abajo, sin retardo, enciende al de arriba y lo suelta
    auto modelo = [&](int k) { auto& a = parts[(size_t)k]; if (a.def->id != "acople_modelo" || a.at.kind != AK::Stack || a.parent < 0) return false; int m = 0, d = 0; for (auto& p : parts) m += p.def->type == PT::SolidS; if (m < 2) return false; auto s = subtree(k); for (int i : s) d += parts[(size_t)i].def->type == PT::SolidS; if (!d || d == m) return false; if (a.at.pn == 0) for (int i : s) { auto& p = parts[(size_t)i]; if (p.def->type == PT::SolidS && p.cfg.delay < 0) p.cfg.delay = 0; } return true; };
    std::vector<int> sec(n, -1), ord; for (size_t i = 0; i < n; i++) if (parts[i].parent < 0) { ord.push_back((int)i); sec[i] = (int)i; } for (size_t a = 0; a < ord.size(); a++) for (size_t i = 0; i < n; i++) if (parts[i].parent == ord[a] && sec[i] < 0) { sec[i] = parts[i].def->type == PT::Decoupler || modelo((int)i) ? (int)i : sec[(size_t)ord[a]]; ord.push_back((int)i); }
    int st = 0; auto isB = [&](int s) { return parts[(size_t)s].parent >= 0 && parts[(size_t)s].def->x["radial"].b(); }; auto childs = [&](int s) { std::vector<int> v; for (size_t i = 0; i < n; i++) if (sec[i] == (int)i && parts[i].parent >= 0 && sec[(size_t)parts[i].parent] == s) v.push_back((int)i); return v; };
    auto motor = [](const PartDef& d) { return d.type == PT::Engine || d.type == PT::SolidS || (d.type == PT::SolidL && d.id != "motor_separacion" && d.id != "retro_aterrizaje") || d.type == PT::Hybrid || d.type == PT::WaterNozzle; };
    std::function<void(int, int)> light = [&](int s, int k) { for (size_t i = 0; i < n; i++) if (sec[i] == s && motor(*parts[i].def)) parts[i].stage = k; for (int c : childs(s)) if (isB(c)) light(c, k); };
    std::function<bool(int)> has = [&](int s) { for (size_t i = 0; i < n; i++) if (sec[i] == s && motor(*parts[i].def)) return true; for (int c : childs(s)) if (isB(c) && has(c)) return true; return false; };
    std::function<void(int, bool)> run = [&](int s, bool suelta) { // suelta: recien se corto por abajo; enciende en la misma etapa
        std::vector<int> ax, ra; for (int c : childs(s)) (isB(c) ? ra : ax).push_back(c); bool below = false; double z0 = (parts[(size_t)s].pos).z; std::vector<int> low, up; for (int c : ax) (parts[(size_t)c].pos.z <= z0 + 1e-6 || parts[(size_t)c].at.pn != 1 ? low : up).push_back(c);
        for (int c : low) run(c, false); if (!low.empty()) { st++; below = true; for (int c : low) parts[(size_t)c].stage = st; }
        if (has(s)) { if (!below && !suelta) st++; light(s, st); if (below) for (size_t i = 0; i < n; i++) if (parts[i].def->type == PT::SolidL && parts[i].def->id == "motor_separacion") for (int c : low) if (sec[i] == c) parts[i].stage = st; }
        if (!ra.empty()) { std::map<int, std::vector<int>> g; for (int c : ra) g[parts[(size_t)c].sym ? parts[(size_t)c].sym : -c - 1].push_back(c); for (auto& k : g) { st++; for (int c : k.second) { parts[(size_t)c].stage = st; for (size_t i = 0; i < n; i++) if (sec[i] == c && parts[i].def->id == "motor_separacion") parts[i].stage = st; } } }
        bool f = false; for (size_t i = 0; i < n; i++) if (sec[i] == s && (parts[i].def->type == PT::Fairing || parts[i].def->type == PT::Escape)) { if (!f) st++; f = true; parts[i].stage = st; }
        for (int c : up) { st++; parts[(size_t)c].stage = st; run(c, true); }
    };
    int root = ord[0]; run(root, false); int esc = 0, dos = 0; for (auto& p : parts) { if (p.def->type == PT::Escape) esc = p.stage; } if (esc) { std::map<int, bool> pr; for (auto& p : parts) if (motor(*p.def) && p.stage > 0) pr[p.stage] = true; for (auto& k : pr) if (k.first > 1) { dos = k.first; break; } if (!dos) dos = 1; if (esc > dos + 1) for (auto& p : parts) { if (p.def->type == PT::Escape) p.stage = dos + 1; else if (p.stage > dos && p.stage < esc) p.stage++; } }   // la torre de escape se va apenas anda la segunda etapa
    for (size_t i = 0; i < n; i++) if (parts[i].def->type == PT::Dispenser) parts[i].stage = ++st; bool ch = false; for (size_t i = 0; i < n; i++) if (parts[i].def->type == PT::Chute && sec[i] == root) { if (!ch) st++; ch = true; parts[i].stage = st; } int first = 1; for (auto& p : parts) if (p.def->type == PT::Clamp || p.def->type == PT::Launcher) p.stage = first;
}
void Craft::bounds(dvec3& lo, dvec3& hi) const {
    lo = dvec3(1e30); hi = dvec3(-1e30); for (auto& p : parts) { double r = p.ph.lateral ? p.D : maxv(p.ph.rb, p.ph.rt); for (int k = 0; k < 8; k++) { dvec3 q = p.ph.lateral ? dvec3(k & 1 ? p.ph.depth : 0, k & 2 ? r / 2 : -r / 2, k & 4 ? p.L / 2 : -p.L / 2) : dvec3(k & 1 ? r : -r, k & 2 ? r : -r, k & 4 ? p.L : 0); q = p.pos + p.rot * q; lo = vmin(lo, q); hi = vmax(hi, q); } } if (parts.empty()) lo = hi = dvec3(0);
}

// ---------- Guardado ----------
Json Craft::save() const {
    Json j = Json::object(); j.set("version", 1); j.set("nombre", name); if (!note.empty()) j.set("nota", note); if (!author.empty()) j.set("autor", author); if (plan.alt > 0) { Json k = Json::object(); k.set("ap", "ascenso"); k.set("alt", plan.alt); if (plan.inc >= 0) k.set("inc", plan.inc); if (plan.reserve > 0) k.set("reserva", plan.reserve); j.set("vuelo", k); } j.set("sig", nextUid); j.set("sim", nextSym); Json A = Json::array(); const PartCfg z; const Paint pz;
    for (auto& p : parts) {
        Json o = Json::object(); o.set("id", p.def->id); o.set("u", p.uid); if (p.parent >= 0) { o.set("p", parts[(size_t)p.parent].uid); Json a = Json::array(); a.push((int)p.at.kind); a.push(p.at.pn); a.push(p.at.cn); a.push(p.at.z); a.push(p.at.az); a.push(p.at.twist); a.push(p.at.frac); o.set("a", a); }
        if (length2(p.at.off) > 0) o.set("d", toJson(p.at.off)); if (std::fabs(p.at.turn.w) < 1 - 1e-12) o.set("g", toJson(p.at.turn)); Json m = Json::array(); m.push(p.D); m.push(p.L); if (p.D2 > 0) m.push(p.D2); o.set("m", m); if (p.stage) o.set("e", p.stage); if (p.sym) o.set("s", p.sym); if (p.groups) o.set("gr", (int)p.groups); if (p.mirror) o.set("esp", true); if (p.target >= 0) { o.set("dest", p.target); o.set("dp", toJson(p.tpos)); }
        Json c = Json::object(); auto num = [&](const char* k, double v, double d) { if (v != d) c.set(k, v); }; const PartCfg& q = p.cfg; if (q.prop >= 0) c.set("prop", propInfo(q.prop).id); num("lleno", q.fill, z.fill); num("pres", q.press, z.press); num("pared", q.wall, z.wall); num("emp", q.thr, z.thr); if (!q.gimbal) c.set("cardan", false); num("agua", q.water, z.water); num("bar", q.bar, z.bar); num("abre", q.deployAlt, z.deployAlt); num("ret", q.delay, z.delay); num("fza", q.force, z.force); num("masa", q.mass, z.mass); if (q.crossfeed) c.set("cruza", true); if (q.inv) c.set("inv", true); if (q.paint) c.set("pinta", true); num("pc", q.pc, z.pc); num("eps", q.eps, z.eps); num("ciclo", q.cycle, z.cycle); num("nc", q.nc, z.nc); num("trip", q.crew, z.crew); num("ang", q.angle, z.angle); if (c.size()) o.set("c", c);
        Json t = Json::object(); if (!p.paint.design.empty()) t.set("d", p.paint.design); if (p.paint.c[0] != pz.c[0] || p.paint.c[1] != pz.c[1] || p.paint.c[2] != pz.c[2]) { Json a = Json::array(); for (int i = 0; i < 3; i++) a.push(strf("%06x", p.paint.c[i])); t.set("c", a); } if (p.paint.wear != pz.wear) t.set("v", (double)p.paint.wear); if (p.paint.soot != pz.soot) t.set("h", (double)p.paint.soot); if (t.size()) o.set("t", t); A.push(o);
    }
    j.set("piezas", A); return j;
}
bool Craft::load(const Json& j, std::string* err) {
    Craft n; n.name = j["nombre"].str("Sin nombre"); n.note = j["nota"].str(); n.author = j["autor"].str(); { const Json& k = j["vuelo"]; const double al = k["alt"].num(0); if (al > 0 && al < 1e7) { n.plan.alt = al; n.plan.inc = k["inc"].num(-1); n.plan.reserve = clampv(k["reserva"].num(0), 0., .6); } } n.nextUid = j["sig"].i(1); n.nextSym = j["sim"].i(1); const auto& C = Catalog::get(); std::vector<int> pu;
    for (auto& o : j["piezas"].arr()) {
        const PartDef* d = C.find(o["id"].str()); if (!d) { if (err) *err += "falta la pieza " + o["id"].str() + "; "; return false; } CraftPart p; p.def = d; p.uid = o["u"].i(); pu.push_back(o["p"].isNull() ? -1 : o["p"].i()); auto& a = o["a"]; p.at.kind = pu.back() < 0 ? AK::Root : (AK)clampv(a[(size_t)0].i(), 1, 4); p.at.pn = a[1].i(); p.at.cn = a[2].i(); p.at.z = a[3].num(); p.at.az = a[4].num(); p.at.twist = a[5].num(); p.at.frac = a[6].num(.5); p.at.off = toVec3(o["d"]); if (!o["g"].isNull()) p.at.turn = toQuat(o["g"]);
        auto lim = [](double v, double lo, double hi) { return clampv(std::isfinite(v) ? v : lo, lo, hi); }; p.D = lim(o["m"][(size_t)0].num(d->d[2]), d->d[0], d->d[1]); p.L = lim(o["m"][1].num(d->l[2]), minv(d->l[0], .001), maxv(d->l[1], 200.)); p.D2 = o["m"][2].num(0); p.stage = clampv(o["e"].i(), 0, 99); p.sym = o["s"].i(); p.groups = (u16)o["gr"].i(); p.mirror = o["esp"].b(); p.target = o["dest"].isNull() ? -1 : o["dest"].i(); p.tpos = toVec3(o["dp"]);
        auto& c = o["c"]; PartCfg& q = p.cfg; if (c["prop"].type() == Json::Str) q.prop = propId(c["prop"].str()); q.fill = clampv(c["lleno"].num(1), 0., 1.); q.press = c["pres"].num(0); q.wall = clampv(c["pared"].num(1), .3, 6.); q.thr = clampv(c["emp"].num(1), 0., p.def->type == PT::SolidL ? 3. : 1.); q.gimbal = c["cardan"].b(true); q.water = clampv(c["agua"].num(.33), 0., 1.); q.bar = clampv(c["bar"].num(6), 0., 30.); q.deployAlt = c["abre"].num(0); q.delay = c["ret"].num(-1); q.force = clampv(c["fza"].num(1), .1, 5.); q.mass = c["masa"].num(0); q.crossfeed = c["cruza"].b(); q.inv = c["inv"].b(); q.paint = c["pinta"].b(); q.pc = c["pc"].num(0); q.eps = c["eps"].num(0); q.cycle = c["ciclo"].i(-1); q.nc = c["nc"].i(0); q.crew = c["trip"].i(-1); q.angle = c["ang"].num(0);
        auto& t = o["t"]; p.paint.design = t["d"].str(); for (int i = 0; i < 3; i++) if (t["c"][(size_t)i].type() == Json::Str) p.paint.c[i] = (u32)strtoul(t["c"][(size_t)i].str().c_str(), nullptr, 16); p.paint.wear = (float)clampv(t["v"].num(.45), 0., 1.); p.paint.soot = (float)clampv(t["h"].num(0), 0., 1.); n.parts.push_back(p);
    }
    for (size_t i = 0; i < n.parts.size(); i++) { n.parts[i].parent = pu[i] < 0 ? -1 : n.index(pu[i]); n.nextUid = maxv(n.nextUid, n.parts[i].uid + 1); n.nextSym = maxv(n.nextSym, n.parts[i].sym + 1); if (pu[i] >= 0 && n.parts[i].parent < 0) { if (err) *err += "pieza sin padre; "; return false; } }
    n.layout(); *this = std::move(n); return !parts.empty();
}

} // namespace ig

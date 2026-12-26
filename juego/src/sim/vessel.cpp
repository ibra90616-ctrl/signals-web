#include "sim/torre.h"

namespace ig {

static const dvec3 ZZ(0, 0, 1);
static double endR(const VPart& p, bool top) { return top ? p.ph.rt : p.ph.rb; }
static bool waterPart(const VPart& p) { return p.is(PT::Bottle) || p.is(PT::WaterCoupler) || p.is(PT::WaterNozzle); }

// ---------- Armado ----------
void VPart::specs() { // motor o solido segun el tamano: se calcula al armar y al cargar una partida
    const PartDef& d = *def; if (d.type == PT::Engine) e = engineSpec(d, D, cfg); else if (d.type != PT::Hybrid) s = solidSpec(d, D, L, &cfg);
    if (d.type == PT::Hybrid) { double k = sqr(D / d.d[2]); s.isp = d.xn("isp"); s.ispSl = d.xn("isp_sl"); s.Fmax = d.xn("F") * k; s.prop = ph.prop; s.It = s.prop * s.isp * 9.80665; s.tb = s.It / s.Fmax; s.de = .45 * D; }
}
Vessel Vessel::fromCraft(const Craft& c) {
    Vessel s; s.name = c.name; s.plan = c.plan; size_t n = c.parts.size(); std::vector<int> map(n, -1); auto tierra = [&](int i) { PT t = c.parts[(size_t)i].def->type; return t == PT::Launcher || t == PT::Clamp; };
    for (size_t i = 0; i < n; i++) if (!tierra((int)i)) {
        const CraftPart& p = c.parts[i]; map[i] = (int)s.parts.size(); VPart v; v.def = p.def; v.ph = p.ph; v.cfg = p.cfg; v.paint = p.paint; v.uid = p.uid; v.parent = p.parent; v.stage = p.stage; v.sym = p.sym; v.groups = p.groups; v.at = p.at; v.pos = p.pos; v.rot = p.rot; v.D = p.D; v.L = p.L; v.D2 = p.D2; v.target = p.target; v.tpos = p.tpos; v.soot = p.paint.soot; v.mirror = p.mirror;
        const PartDef& d = *p.def; v.dry = v.ph.dry; double trip = d.xn("trip"); if (trip > 0) v.dry += 95 * (p.cfg.crew < 0 ? trip : p.cfg.crew);
        if (d.type == PT::Tank) { v.ox = v.ph.ox.cap * p.cfg.fill; v.fu = v.ph.fu.cap * p.cfg.fill; } else if (d.type != PT::Bottle) v.fu = v.ph.prop * (d.type == PT::Capsule || d.type == PT::Satellite ? p.cfg.fill : 1);
        if (d.type == PT::Shield && d.x["clase"].str() == "ablativo") v.abl = v.abl0 = (d.rad == 1 ? p.D * p.L : PI / 4 * p.D * p.D * 1.12) * 13.5 * d.xn("esp") / .05 * p.cfg.wall; if (d.type == PT::Capsule && d.xn("abl") > 0) v.abl = v.abl0 = d.xn("abl") * sqr(p.D / d.d[2]); /* las capsulas viejas llevan el escudo pegado al casco */ v.specs(); if (d.type == PT::Engine) v.ign = v.e.ignitions;
        s.parts.push_back(v);
    }
    int root = -1; for (auto& v : s.parts) { int p = v.parent; while (p >= 0 && tierra(p)) p = c.parts[(size_t)p].parent; v.parent = p < 0 ? -1 : map[(size_t)p]; } for (size_t i = 0; i < s.parts.size(); i++) if (s.parts[i].parent < 0) { if (root < 0) root = (int)i; else s.parts[i].parent = root; }
    s.stages = c.stages(); s.rebuild(); s.charge = s.chargeMax; s.massProps(false); s.reach(); return s;
}

void Vessel::rebuild() {
    size_t n = parts.size(); if (!n) return;
    { // padres antes que hijos
        std::vector<int> o, m(n, -1); for (size_t i = 0; i < n; i++) if (parts[i].parent < 0) o.push_back((int)i); std::vector<std::vector<int>> k(n); for (size_t i = 0; i < n; i++) if (parts[i].parent >= 0) k[(size_t)parts[i].parent].push_back((int)i); for (size_t a = 0; a < o.size(); a++) for (int c : k[(size_t)o[a]]) o.push_back(c);
        std::vector<VPart> q; q.reserve(n); for (int i : o) { m[(size_t)i] = (int)q.size(); q.push_back(std::move(parts[(size_t)i])); } for (auto& p : q) if (p.parent >= 0) p.parent = m[(size_t)p.parent]; parts.swap(q); n = parts.size();
    }
    // Uniones: lugar, normal y resistencia
    for (auto& p : parts) p.onSide = false;
    for (size_t i = 0; i < n; i++) { // u: la pieza que guarda la union; c y P: hija y padre tal como se armaron (tras un acople el arbol puede recorrerse al reves)
        VPart& u = parts[i]; if (u.parent < 0) continue; const int ic = u.flip ? u.parent : (int)i, ip = u.flip ? (int)i : u.parent; VPart& c = parts[(size_t)ic]; const VPart& P = parts[(size_t)ip]; const Attach& at = u.at; dvec3 z = c.rot * ZZ;
        if (at.kind == AK::Surface || at.kind == AK::Side) {
            c.onSide = true; if (c.ph.lateral) { u.Jp = c.pos; u.Jn = c.rot * dvec3(1, 0, 0); } else { dvec3 m = c.pos + z * (at.frac * c.L), pz = P.rot * ZZ, d = P.ph.lateral ? P.rot * dvec3(1, 0, 0) : m - P.pos; if (!P.ph.lateral) d = d - pz * dot(d, pz); u.Jn = normalize(d); u.Jp = m - u.Jn * maxv(c.ph.rb, c.ph.rt); }
            const VPart& l = c.ph.lateral || !P.ph.lateral ? c : P; u.Ja = u.Jt = l.ph.nAllow; u.Jm = maxv(l.ph.mAllow, l.ph.nAllow * l.L * .3); u.jside = true; if ((c.is(PT::Strut) || c.is(PT::Feed)) && c.target >= 0) { double S = PI * c.D * c.D * .06 * 3.5e8; u.Ja = u.Jt = S; u.Jm = S * maxv(c.L, .2) * .25; } if (c.is(PT::CatchPin)) { const double F = c.def->xn("carga", 2e5) * 9.81 * sqr(c.D / c.def->d[2]) * 1.5; u.Ja = u.Jt = maxv(u.Ja, F); u.Jm = maxv(u.Jm, F * c.D * 1.1); }   /* barra sostenida de las dos puntas */ if (c.is(PT::Leg)) { const double F = c.def->xn("carga", 1000) * 9.81 * sqr(c.D / c.def->d[2]) * 1.8; u.Ja = u.Jt = maxv(u.Ja, F); u.Jm = maxv(u.Jm, F * c.L * .3); }   // la pata llega al tope de su carrera antes de arrancarse
        } else { bool top = at.kind == AK::Stack && at.cn == 1; u.Jp = c.pos + (top ? z * c.L : dvec3(0)); u.Jn = top ? -z : z; u.Ja = minv(P.ph.nAllow, c.ph.nAllow); u.Jm = minv(P.ph.mAllow, c.ph.mAllow); u.Jt = minv(P.ph.tAllow, c.ph.tAllow); u.jside = false; if (c.is(PT::Engine)) { u.Ja = c.ph.nAllow; u.Jm = c.ph.mAllow; u.Jt = c.ph.tAllow; } if (at.kind == AK::Inside && !c.is(PT::Engine)) u.Jm = maxv(u.Jm, u.Ja * minv(c.L, P.L) * .5); u.Ju = top ? ip : ic; u.JaU = c.is(PT::Engine) ? u.Ja : parts[(size_t)u.Ju].ph.nAllow; u.JaL = c.is(PT::Engine) ? u.Ja : (top ? c : P).ph.nAllow; }
        if (u.flip) u.Jn = -u.Jn;
    }
    for (size_t i = 0; i < n; i++) if (parts[i].is(PT::Escape)) for (int k = (int)i; k > 0 && !parts[(size_t)k].is(PT::Capsule) && parts[(size_t)k].parent >= 0; k = parts[(size_t)k].parent) { VPart& c = parts[(size_t)k]; const double F = 2.5 * maxv(parts[i].s.Fmax, parts[i].s.It / maxv(.1, parts[i].s.tb)); c.Ja = maxv(c.Ja, F); c.Jt = maxv(c.Jt, F); c.JaU = maxv(c.JaU, F); c.JaL = maxv(c.JaL, F); c.Jm = maxv(c.Jm, F * c.D * .5); }   // de la torre a la capsula: tiene que aguantar el tiron del escape
    for (size_t i = 0; i < n; i++) { VPart& c = parts[i]; if (c.parent < 0 || !c.is(PT::Chute)) continue; const PartDef& d = *c.def; double A = d.xn("area") * sqr(c.D / d.d[2]), F = 1.5 * A * d.xn("cd", .8) * d.xn("qmax", 1e4) * (d.level >= 3 && d.xn("piloto") <= 0 ? .16 : 1); c.Ja = maxv(c.Ja, F); c.Jt = maxv(c.Jt, F); c.Jm = maxv(c.Jm, F * maxv(c.D, c.L)); }   // los arneses se dimensionan para el tiron de apertura
    for (size_t i = 0; i < n; i++) if (parts[i].is(PT::Strut) && parts[i].target >= 0 && parts[i].parent >= 0) { // los puntales refuerzan las uniones del camino que saltean
        int t = -1; for (size_t k = 0; k < n; k++) if (parts[k].uid == parts[i].target) t = (int)k; if (t < 0) continue; double S = PI * parts[i].D * parts[i].D * .06 * 3.5e8; std::vector<int> a, b; for (int k = parts[i].parent; k >= 0; k = parts[(size_t)k].parent) a.push_back(k); for (int k = t; k >= 0; k = parts[(size_t)k].parent) b.push_back(k); while (!a.empty() && !b.empty() && a.back() == b.back()) { a.pop_back(); b.pop_back(); }
        a.insert(a.end(), b.begin(), b.end()); for (int k : a) { VPart& c = parts[(size_t)k]; double l = length(parts[i].pos - c.Jp); c.Ja += S * .8; c.JaU += S * .8; c.JaL += S * .8; c.Jt += S * .8; c.Jm += S * maxv(l, .1) * .8; } }
    for (auto& c : parts) { c.boca = 0; if (!c.is(PT::Chute) || c.onSide || c.parent < 0 || c.at.kind != AK::Inside || c.flip) continue; const VPart& P = parts[(size_t)c.parent]; const dvec3 z = P.rot * ZZ; const double k = c.D / c.def->d[2]; if (dot(c.rot * ZZ, z) > .9) c.boca = maxv(0., P.L - dot(c.at3(c.def->hasCanopy ? c.def->canopy * k : dvec3(0, 0, c.L)) - P.pos, z)); }
    // Circuitos de propelente
    std::vector<int> g(n); for (size_t i = 0; i < n; i++) g[i] = (int)i; std::function<int(int)> f = [&](int a) { while (g[(size_t)a] != a) a = g[(size_t)a] = g[(size_t)g[(size_t)a]]; return a; };
    auto cierra = [](const VPart& p) { return ((p.is(PT::Decoupler) || p.is(PT::Dock)) && !p.cfg.crossfeed) || (p.is(PT::Satellite) && !p.cfg.crossfeed) || p.is(PT::Cargo); }; for (size_t i = 1; i < n; i++) if (!cierra(parts[i]) && !cierra(parts[(size_t)parts[i].parent])) g[(size_t)f((int)i)] = f(parts[i].parent);
    groups.clear(); std::map<int, int> id; for (size_t i = 0; i < n; i++) { int r0 = f((int)i); if (!id.count(r0)) { id[r0] = (int)groups.size(); groups.push_back({}); } parts[i].group = id[r0]; if (parts[i].is(PT::Tank) || ((parts[i].is(PT::Capsule) || parts[i].is(PT::Satellite)) && parts[i].ph.propId >= 0)) groups[(size_t)parts[i].group].tanks.push_back((int)i); }
    for (size_t i = 0; i < n; i++) if (parts[i].is(PT::Feed) && parts[i].target >= 0 && parts[i].parent >= 0) for (size_t k = 0; k < n; k++) if (parts[k].uid == parts[i].target) { int a = parts[(size_t)parts[i].parent].group, b = parts[k].group; if (a != b) groups[(size_t)b].feeders.push_back(a); }
    // Control a chorro
    rcs.clear(); for (size_t i = 0; i < n; i++) {
        const VPart& p = parts[i]; const PartDef& d = *p.def; bool cap = p.is(PT::Capsule); if (!(p.is(PT::Rcs) || cap || (p.is(PT::Tank) && d.xn("F") > 0)) || d.noz.empty()) continue; double k = p.D / d.d[2], kz = p.L / d.l[2]; Thruster t; t.part = (int)i; t.prop = propId(d.x["prop"].str()); t.F = (cap ? d.xn("rcs") : d.xn("F")) * 1000 * k * k; t.isp = d.xn("isp", t.prop == P_H2O2 ? 160 : 285); if (t.F <= 0) continue;
        for (size_t j = 0; j < d.noz.size(); j++) { t.p = p.at3(d.noz[j].p * dvec3(k, k, cap ? kz : k)); t.d = -(p.rot * d.noz[j].d); t.noz = (int)j; rcs.push_back(t); }
    }
    double old = chargeMax; chargeMax = 0; for (auto& p : parts) { double k = p.def->m > 0 ? partMassScaled(*p.def, p.D, p.L) / p.def->m : 1; chargeMax += (p.def->xn("kwh") + p.def->xn("bat")) * k; } if (old > 0) charge = minv(charge, chargeMax);
    // Botellas de agua a presion
    ws.bottles.clear(); ws.nozzle = -1; ws.V = 0; for (size_t i = 0; i < n; i++) if (parts[i].is(PT::WaterNozzle)) ws.nozzle = (int)i; if (ws.nozzle >= 0) { std::vector<int> q{ws.nozzle}; std::vector<char> v(n, 0); v[(size_t)ws.nozzle] = 1; for (size_t a = 0; a < q.size(); a++) for (size_t i = 0; i < n; i++) if (!v[i] && waterPart(parts[i]) && (parts[i].parent == q[a] || parts[(size_t)q[a]].parent == (int)i)) { v[i] = 1; q.push_back((int)i); } for (int i : q) if (parts[(size_t)i].is(PT::Bottle)) { ws.bottles.push_back(i); VPart& b = parts[(size_t)i]; ws.V += b.ph.vol; b.ph.fu = {b.L * .03, b.L, b.ph.vol / (b.L * .97), b.ph.vol * 998}; } double th = parts[(size_t)ws.nozzle].def->xn("garganta"); ws.A = PI / 4 * th * th; ws.cd = parts[(size_t)ws.nozzle].def->xn("cd", .97); std::sort(ws.bottles.begin(), ws.bottles.end(), [&](int a, int b) { return parts[(size_t)a].pos.z < parts[(size_t)b].pos.z; }); }
    for (auto& p : parts) { const PartDef& d = *p.def; p.k = PartK(); p.k.movil = d.xn("movil"); p.k.cabecera = p.is(PT::Tank) && d.xn("cabecera") > 0; double tq = p.is(PT::Wheel) || p.is(PT::Command) ? d.xn("torque") : 0, sc = d.m > 0 ? partMassScaled(d, p.D, p.L) / d.m : 1; p.k.torque = tq * sc; p.k.hmax = d.xn("h", tq * 40) * sc; if (p.is(PT::Rover) || p.is(PT::RoverWheel)) { p.k.kw = d.xn("kw") * sqr(p.D / d.d[2]) / maxv(1., (double)d.wheels.size()); p.k.vmax = d.xn("vmax", 3); }
        p.k.w = d.xn("w") / 1000; if (p.is(PT::Generator)) { p.k.w *= sc; p.k.kgkwh = d.xn("kgkwh"); } if (p.is(PT::Panel)) { const double al = d.xn("alas"), ab = d.xn("abanico"), ro = d.xn("rollo"); p.k.abre = al > 0 || ab > 0 || ro > 0; p.k.wide = p.D * p.L * (al > 0 ? al : ab > 0 ? PI / 4 * p.D / p.L : ro > 0 ? ro : 1); p.k.efi = d.xn("efi", .28); } }
    geometry(); findPorts(); for (auto& p : parts) p.F = p.M = dvec3(0); eff.clear(); tRest = 0; rest = false;
}

// Bocas de acople: la punta del puerto que mira hacia afuera (o hacia el otro puerto, si esta acoplado).
void Vessel::findPorts() {
    bocas.clear(); for (size_t i = 0; i < parts.size(); i++) { const VPart& p = parts[i]; if (!p.is(PT::Dock)) continue; int nb[2] = {-1, -1}; if (p.parent >= 0 && p.at.kind == AK::Stack && p.ownNode() <= 1) nb[p.ownNode()] = p.parent; for (size_t k = i + 1; k < parts.size(); k++) if (parts[k].parent == (int)i && parts[k].at.kind == AK::Stack && parts[k].parNode() <= 1) nb[parts[k].parNode()] = (int)k;
        auto dk = [&](int k) { return nb[k] >= 0 && parts[(size_t)nb[k]].is(PT::Dock); }; int m = dk(1) ? 1 : dk(0) ? 0 : nb[1] < 0 ? 1 : nb[0] < 0 ? 0 : p.parent >= 0 && nb[1] == p.parent ? 0 : 1; Port o; o.part = (int)i; o.node = m; o.other = nb[m]; o.busy = nb[m] >= 0; o.p = p.at3({0, 0, m ? p.L : 0}); o.d = p.rot * dvec3(0, 0, m ? 1 : -1); o.up = p.rot * dvec3(1, 0, 0); o.D = p.D; bocas.push_back(o); }
}
void Vessel::reframe(const dquat& X) {
    for (auto& p : parts) { p.pos = X * p.pos; p.rot = normalize(X * p.rot); p.hw = X * p.hw; p.com = X * p.com; } bool fija = held || rail || rest, dorm = rest; com = X * com; q = normalize(q * X.conj()); w = X * w; if (fija) pinQ = normalize(pinQ * X.conj()); trim = lastU = mctl = dvec3(0); aFelt = X * aFelt; aInst = X * aInst; alp = X * alp; ctl.att = normalize(ctl.att * X.conj()); rebuild(); massProps(false); reach(); rest = dorm;
}
void Vessel::compactStages() {
    std::vector<int> u; for (auto& p : parts) if (p.stage > 0) u.push_back(p.stage); std::sort(u.begin(), u.end()); u.erase(std::unique(u.begin(), u.end()), u.end()); int hechas = 0; for (int k : u) hechas += k <= stage; for (auto& p : parts) if (p.stage > 0) p.stage = (int)(std::lower_bound(u.begin(), u.end(), p.stage) - u.begin()) + 1; stage = hechas; stages = (int)u.size();
}

// Distancia del centro de masa a la punta mas lejana.
void Vessel::reach() { radius = 0; for (auto& p : parts) for (int k = 0; k < 2; k++) { const PartPhys& h = p.ph; radius = maxv(radius, length(p.at3(h.lateral ? dvec3(h.depth, 0, k ? p.L / 2 : -p.L / 2) : dvec3(0, 0, k ? p.L : 0)) - com) + (h.lateral ? 0 : maxv(h.rb, h.rt))); } }
// Geometria para el aire y puntos de contacto.
void Vessel::geometry() {
    size_t n = parts.size(); double lo = 1e9, hi = -1e9; reach();
    std::vector<double> ct(n, 0), cb(n, 0), rtN(n, 0), rbN(n, 0); auto cover = [&](size_t i, int node, double r) { if (node == 1) { ct[i] = maxv(ct[i], PI * r * r); rtN[i] = maxv(rtN[i], r); } else if (node == 0) { cb[i] = maxv(cb[i], PI * r * r); rbN[i] = maxv(rbN[i], r); } };
    for (size_t i = 0; i < n; i++) { const VPart& c = parts[i]; if (c.parent < 0 || c.at.kind != AK::Stack) continue; const VPart& P = parts[(size_t)c.parent]; const int a = c.ownNode(), b = c.parNode(); if (a <= 1) cover(i, a, endR(P, b == 1)); if (b <= 1) cover((size_t)c.parent, b, endR(c, a == 1)); }
    for (size_t i = 0; i < n; i++) { // que queda adentro de otra pieza
        VPart& p = parts[i]; p.shield = false; if (losetas(*p.def)) { p.shield = p.parent >= 0 && parts[(size_t)p.parent].shield; continue; } dvec3 c = p.ph.lateral ? p.at3({p.ph.depth * .5, 0, 0}) : p.at3({0, 0, p.L / 2}); for (size_t k = 0; k < n && !p.shield; k++) { const VPart& s = parts[k]; const bool metida = p.at.kind == AK::Inside && p.parent == (int)k; if (k == i || s.half || !(metida || isShell(*s.def) || s.is(PT::Tube) || s.is(PT::Bay) || (s.is(PT::Nose) && s.def->level < 3) || (s.is(PT::Struct) && s.def->x["porta"].b()))) continue; if (isShell(*p.def) && !isShell(*s.def)) continue; dvec3 q = rotInv(s.rot, c - s.pos); double z = clampv(q.z, 0., s.L); if (q.z < -.02 * s.L || q.z > s.L * 1.02) continue; if (std::hypot(q.x, q.y) + (p.ph.lateral ? p.ph.depth * .4 : maxv(p.ph.rb, p.ph.rt) * .3) < radiusAt(*s.def, s.ph, z) * 1.0 && maxv(p.ph.rb, p.ph.rt) <= s.D * .52 * maxv(1., s.def->xn("ancho", 1))) p.shield = true; } }
    touch.clear(); auto pt = [&](size_t i, const dvec3& l, u8 k = 0) { Contact c; c.part = (int)i; c.lp = l; c.kind = k; touch.push_back(c); };
    for (size_t i = 0; i < n; i++) {
        VPart& p = parts[i]; const PartDef& d = *p.def; Geo& g = p.g; g = Geo(); const PartPhys& h = p.ph; double R = p.D / 2, Ab = PI * h.rb * h.rb, At = PI * h.rt * h.rt; const bool los = losetas(d); if (!los) for (int k = 0; k < 2; k++) { dvec3 q = p.at3(h.lateral ? dvec3(h.depth, 0, k ? p.L / 2 : -p.L / 2) : dvec3(0, 0, k ? p.L : 0)); double rr = h.lateral ? 0 : maxv(h.rb, h.rt); lo = minv(lo, q.z - (p.rot * ZZ).z * 0 - rr * std::fabs((p.rot * dvec3(1, 0, 0)).z)); hi = maxv(hi, q.z + rr * std::fabs((p.rot * dvec3(1, 0, 0)).z)); }
        g.rough = mixd(8e-6, 9e-5, p.paint.wear); if (p.shield) { if (p.is(PT::Leg)) pt(i, {0, 0, 0}, 1); continue; } bool side = p.onSide;   // las patas guardadas adentro de un faldon asoman por abajo
        if (los) { // forran la piel del padre: media cascara con el mismo eje (mira hacia -Y de la pieza) o un panel apoyado en el costado
            const VPart* P = p.parent >= 0 ? &parts[(size_t)p.parent] : nullptr; const dvec3 z = P ? P->rot * ZZ : p.rot * ZZ; dvec3 x = P ? p.pos - P->pos : dvec3(0); x -= z * dot(x, z); const double Rp = P && !P->ph.lateral ? maxv(P->ph.rb, P->ph.rt) : R; const bool forro = length(x) < .3 * Rp; dvec3 o = forro ? p.rot * dvec3(0, -1, 0) : x; o -= z * dot(o, z); g.kind = 6; g.cda = length2(o) > 1e-9 ? normalize(o) : dvec3(1, 0, 0); g.th = forro ? PI / 2 : std::asin(minv(1., R / maxv(Rp, 1e-3))); g.rn = Rp; g.cp = {0, forro ? -R * .64 : 0, p.L / 2}; continue; }
        if (p.is(PT::Fin) || p.is(PT::GridFin) || p.is(PT::Flap)) {
            double Rp = p.parent >= 0 ? maxv(parts[(size_t)p.parent].ph.rb, parts[(size_t)p.parent].ph.rt) : R;
            if (p.is(PT::Fin)) { double la = d.xn("punta", .5), fl = d.xn("flecha", .6), b = p.D, c = p.L, S = b * c * (1 + la) / 2, mac = 2. / 3 * c * (1 + la + la * la) / (1 + la), y = b / 3 * (1 + 2 * la) / (1 + la); g.kind = 2; g.S = S; g.AR = 2 * b * b / S; double tm = fl - (1 - la) * c / (2 * b); g.cs = 1 / std::sqrt(1 + tm * tm); g.Kb = 1 + Rp / (Rp + b); g.cp = {y, 0, c / 2 - fl * y - .25 * mac}; g.th = mac; g.tc = h.wall / mac; g.le = d.xn("perfil"); g.Ap = b; g.rn = h.wall / 2; pt(i, {b, 0, c / 2 - fl * b - la * c}); pt(i, {b, 0, c / 2 - fl * b}); pt(i, {0, 0, -c / 2}); }
            else if (p.is(PT::GridFin)) { g.kind = 3; g.S = p.D * p.L * .85; g.cp = {h.depth * .15 + p.L * .5, 0, 0}; g.rn = .02; } else { g.kind = 4; g.S = p.D * p.L * .92; g.cp = {p.D * .5, 0, 0}; g.rn = .45 * minv(p.D, p.L); pt(i, {p.D, 0, p.L * .4}); pt(i, {p.D, 0, -p.L * .4}); }
            continue;
        }
        if (p.is(PT::Strut) || p.is(PT::Feed)) { g.kind = 5; g.cda = {0, .9 * p.D * p.L, .9 * p.D * p.L}; g.cp = {p.L / 2, 0, 0}; g.rn = p.D / 2; continue; }
        bool caja = p.is(PT::Satellite) || p.is(PT::Rover) || p.is(PT::Cargo) || p.is(PT::Dispenser) || p.is(PT::Module) || p.is(PT::Isru);
        if (h.lateral || (side && !sideAxial(d)) || caja) {
            g.kind = 5; double dep = h.lateral ? h.depth : p.L, k = side ? .75 : 1; if (h.lateral) { g.cda = dvec3(p.D * p.L * 1.05, dep * p.L * .9, dep * p.D * .85) * k; g.cp = {dep * .5, 0, 0}; } else { double s = p.D * p.L; g.cda = dvec3(s * 1.0, s * 1.0, PI / 4 * p.D * p.D * .95) * k; g.cp = {0, 0, p.L / 2}; } g.rn = maxv(.02, .3 * minv(p.D, dep)); if (p.is(PT::Decoupler)) g.cda = g.cda * .6; if (p.is(PT::Leg)) g.cda = dvec3(p.D * p.L * .5, dep * p.L * .3, dep * p.D * .35);
            if (p.is(PT::Leg)) { double k0 = p.D / d.d[2]; (void)k0; pt(i, {0, 0, 0}, 1); } else if (p.is(PT::CatchPin)) { pt(i, zapata(p, -1), 4); pt(i, zapata(p, 1), 4); } else if (p.is(PT::RoverWheel) || p.is(PT::Rover)) { double k0 = p.D / d.d[2]; for (auto& w0 : d.wheels) pt(i, w0 * k0, 2); if (p.is(PT::Rover)) for (int a = 0; a < 4; a++) pt(i, {(a & 1 ? .4 : -.4) * p.D, (a & 2 ? .4 : -.4) * p.D, p.L}); } else if (p.is(PT::Airbag)) { for (int a = 0; a < 4; a++) pt(i, {(a & 1 ? .4 : -.4) * p.D, (a & 2 ? .4 : -.4) * p.D, h.lateral ? 0 : -p.L * .5}, 3); }
            else if (h.lateral) for (int a = 0; a < 4; a++) pt(i, {dep, (a & 1 ? .5 : -.5) * p.D, (a & 2 ? .5 : -.5) * p.L}); else for (int a = 0; a < 8; a++) pt(i, {(a & 1 ? .4 : -.4) * p.D, (a & 2 ? .4 : -.4) * p.D, a & 4 ? p.L : 0}); continue;
        }
        // cuerpo de revolucion
        g.kind = 1; g.nose = (p.is(PT::Nose) || p.is(PT::Fairing) || p.is(PT::Spike) || (p.is(PT::Capsule) && d.shape == Shape::Ogive)) && rtN[i] <= 0; g.blunt = p.is(PT::Shield) || (p.is(PT::Capsule) && d.shape != Shape::Ogive); double V = 0, S = 0, Ap = 0; const int K = g.nose || p.is(PT::Tank) || p.is(PT::Capsule) ? 16 : 2; for (int k = 0; k < K; k++) { double z0 = p.L * k / K, z1 = p.L * (k + 1) / K, r0 = K == 2 ? mixd(h.rb, h.rt, .5 * k) : radiusAt(d, h, z0), r1 = K == 2 ? mixd(h.rb, h.rt, .5 * (k + 1)) : radiusAt(d, h, z1), dz = z1 - z0; V += PI / 3 * dz * (r0 * r0 + r0 * r1 + r1 * r1); S += PI * (r0 + r1) * std::sqrt(dz * dz + sqr(r0 - r1)); Ap += (r0 + r1) * dz; }
        double A0 = Ab, A1 = At; if (p.is(PT::Fairing)) { double k = d.x["forma"].str() == "ancha" ? d.xn("ancho", 1.4) : 1; A0 = Ab * 1; g.fine = p.L * .42 / (p.D * k); g.A = Ab * k * k; } else { g.fine = p.L / p.D; g.A = maxv(Ab, At); } if (p.is(PT::Nose)) A1 = 0; g.dA = A0 - A1; g.th = std::atan2(std::fabs(h.rb - A1 / (PI * maxv(h.rt, 1e-9)) * (h.rt > 0 ? 1 : 0)), p.L); if (g.nose && p.is(PT::Nose)) g.th = std::atan(.5 / g.fine);
        g.zp = std::fabs(g.dA) > 1e-9 * g.A ? clampv((V - p.L * A1) / g.dA, 0., p.L) : p.L / 2; g.Ap = Ap; g.Sw = S; g.Et = maxv(0., A1 - ct[i]); g.Eb = maxv(0., A0 - cb[i]); if (side) { g.Et = A1; g.Eb = A0; }
        if (p.is(PT::Tank) && d.x["domos"].str() == "esfera") { g.Et *= .35; g.Eb *= .35; } if (p.is(PT::Tank) && d.x["domos"].str() == "ojiva") { g.nose = rtN[i] <= 0; g.fine = .28 * p.L / p.D; g.dA = Ab; g.Et = 0; g.zp = p.L * .85; g.A = Ab; } if (p.is(PT::Engine)) { g.Et = 0; g.dA = 0; g.nobase = true; g.Sw = 0; g.Eb = Ab; } if (p.is(PT::SolidS)) g.nobase = false;
        if (p.is(PT::Escape)) { g.Et *= .3; g.Sw *= 1; } g.rn = g.blunt ? p.D * .9 : g.nose ? (d.shape == Shape::Sphere ? R : d.shape == Shape::Ellipse ? R * .6 : R * .12) : R * .4; if (p.is(PT::Shield) && d.x["clase"].str() == "inflable") g.blunt = true;
        int q = p.D < .3 ? 4 : p.D < 2.5 ? 6 : 8; double rb0 = p.is(PT::Fairing) ? std::sqrt(g.A / PI) : h.rb; if (rbN[i] < h.rb * .98) for (int a = 0; a < q; a++) pt(i, {rb0 * std::cos(TAU * a / q), rb0 * std::sin(TAU * a / q), 0}); if (g.nose || h.rt < .12 * h.rb) { if (rtN[i] <= 0) pt(i, {0, 0, p.L}); if (p.is(PT::Fairing)) for (int a = 0; a < q; a++) pt(i, {rb0 * std::cos(TAU * a / q), rb0 * std::sin(TAU * a / q), p.L * .55}); } else if (rtN[i] < h.rt * 1.02) for (int a = 0; a < q; a++) pt(i, {h.rt * std::cos(TAU * a / q), h.rt * std::sin(TAU * a / q), p.L});
    }
    // cuello corto entre dos cuerpos mas anchos (botellas unidas boca con boca, un anillo entre etapas): el aire salta el hueco y casi no frena
    for (size_t i = 0; i < n; i++) { const VPart& p = parts[i]; if (p.g.kind != 1 || p.shield) continue; double* E[2] = {nullptr, nullptr}; double r[2] = {0, 0}; auto cara = [&](int node, VPart& o, int on) { if (node > 1 || on > 1 || o.g.kind != 1 || o.shield) return; E[node] = on ? &o.g.Et : &o.g.Eb; r[node] = on ? o.ph.rt : o.ph.rb; }; if (p.parent >= 0 && p.at.kind == AK::Stack) cara(p.ownNode(), parts[(size_t)p.parent], p.parNode()); for (size_t k = i + 1; k < n; k++) if (parts[k].parent == (int)i && parts[k].at.kind == AK::Stack) cara(parts[k].parNode(), parts[k], parts[k].ownNode()); if (!E[0] || !E[1]) continue; const double hs = minv(r[0], r[1]) - maxv(p.ph.rb, p.ph.rt); if (hs <= 0) continue; const double k = clampv((p.L / hs - 2) / 11, .08, 1.), A = minv(*E[0], *E[1]) * (1 - k); *E[0] -= A; *E[1] -= A; }
    len = maxv(hi - lo, .01);
}

void Vessel::massProps(bool keep) {
    dvec3 c0 = com, s(0); double M = 0;
    for (auto& p : parts) {
        const PartPhys& h = p.ph; double d = maxv(1e-4, p.dry - (p.abl0 - p.abl)); p.m = d + p.ox + p.fu; dvec3 a = h.com * d;
        if (p.is(PT::Tank) || p.is(PT::Bottle)) { auto liq = [&](const Cell& c, double m) { if (m <= 0 || c.cap <= 0) return; double hh = (c.z1 - c.z0) * minv(1., m / c.cap); a += dvec3(0, 0, c.z0 + hh / 2) * m; }; liq(h.ox, p.ox); liq(h.fu, p.fu); } else if (p.fu > 0) a += (h.lateral ? h.com : dvec3(0, 0, p.L * (p.is(PT::SolidL) || p.is(PT::SolidS) ? .5 : .45))) * p.fu;
        p.com = p.at3(a / p.m); s += p.com * p.m; M += p.m;
    }
    mass = M; com = s / M; double xx = 0, yy = 0, zz = 0, xy = 0, xz = 0, yz = 0;
    for (auto& p : parts) {
        const PartPhys& h = p.ph; double liq = p.ox + p.fu, r2 = sqr(maxv(h.rb, h.rt)); dvec3 I0 = h.I * ((p.m - liq) / maxv(1e-9, h.dry)); if (liq > 0 && !h.lateral) { double hh = p.is(PT::Tank) || p.is(PT::Bottle) ? p.L * minv(1., liq / maxv(1e-9, h.ox.cap + h.fu.cap)) : p.L; double t = liq * (hh * hh / 12 + r2 / 4); bool sol = p.is(PT::SolidL) || p.is(PT::SolidS); I0 += dvec3(t, t, liq * r2 * (sol ? .55 : .06)); double dz = 0; if (h.ox.cap > 0) dz = (h.ox.z1 - h.ox.z0) * .5; if (dz > 0 && p.ox > 0 && p.fu > 0) { double mu = p.ox * p.fu / liq, sep = std::fabs((h.ox.z0 + (h.ox.z1 - h.ox.z0) * .5 * p.ox / h.ox.cap) - (h.fu.z0 + (h.fu.z1 - h.fu.z0) * .5 * p.fu / maxv(1e-9, h.fu.cap))); double t2 = mu * sep * sep - liq * hh * hh / 12 + p.ox * sqr((h.ox.z1 - h.ox.z0) * p.ox / h.ox.cap) / 12 + p.fu * sqr((h.fu.z1 - h.fu.z0) * p.fu / maxv(1e-9, h.fu.cap)) / 12; I0.x += t2; I0.y += t2; } }
        p.Io = I0; dvec3 X = p.rot * dvec3(1, 0, 0), Y = p.rot * dvec3(0, 1, 0), Z = p.rot * ZZ, d = p.com - com; double dd = dot(d, d);
        xx += I0.x * X.x * X.x + I0.y * Y.x * Y.x + I0.z * Z.x * Z.x + p.m * (dd - d.x * d.x); yy += I0.x * X.y * X.y + I0.y * Y.y * Y.y + I0.z * Z.y * Z.y + p.m * (dd - d.y * d.y); zz += I0.x * X.z * X.z + I0.y * Y.z * Y.z + I0.z * Z.z * Z.z + p.m * (dd - d.z * d.z);
        xy += I0.x * X.x * X.y + I0.y * Y.x * Y.y + I0.z * Z.x * Z.y - p.m * d.x * d.y; xz += I0.x * X.x * X.z + I0.y * Y.x * Y.z + I0.z * Z.x * Z.z - p.m * d.x * d.z; yz += I0.x * X.y * X.z + I0.y * Y.y * Y.z + I0.z * Z.y * Z.z - p.m * d.y * d.z;
    }
    I = dmat3({xx, xy, xz}, {xy, yy, yz}, {xz, yz, zz}); Iinv = inverse(I); if (keep) { dvec3 dc = com - c0; r += q * dc; v += q * cross(w, dc); }
}

Vessel Vessel::split(int k) {
    size_t n = parts.size(); std::vector<char> in(n, 0); in[(size_t)k] = 1; for (size_t i = (size_t)k + 1; i < n; i++) if (parts[i].parent >= 0 && in[(size_t)parts[i].parent]) in[i] = 1;
    Vessel o = *this; o.id = 0; o.cuts.clear(); o.booms.clear(); o.crushed.clear(); o.held = o.rail = o.release = false; auto keep = [&](Vessel& s, char side) { std::vector<int> m(n, -1); std::vector<VPart> q; for (size_t i = 0; i < n; i++) if (in[i] == side) { m[i] = (int)q.size(); q.push_back(parts[i]); } for (auto& p : q) p.parent = p.parent >= 0 ? m[(size_t)p.parent] : -1; double f = 0, t = 0; for (size_t i = 0; i < n; i++) { double c = parts[i].def->xn("kwh") + parts[i].def->xn("bat"); t += c; if (in[i] == side) f += c; } s.parts.swap(q); if (t > 0) s.charge *= f / t; return s.parts.size(); };
    std::vector<VPart> all = parts; keep(o, 1); parts = all; Vessel me = *this; keep(me, 0); parts.swap(me.parts); charge = me.charge; o.rebuild(); o.massProps(true); o.reach(); rebuild(); massProps(true); reach(); for (Vessel* s : {&o, this}) { auto hay = [&](int u) { for (auto& p : s->parts) if (p.uid == u) return true; return false; }; auto& L = s->ligas; L.erase(std::remove_if(L.begin(), L.end(), [&](const Liga& l) { return !hay(l.a) || !hay(l.b); }), L.end()); s->capt = false; } o.eff.clear(); o.trim = trim = dvec3(0); if (o.ws.nozzle < 0) o.ws.on = false; if (ws.nozzle < 0) ws.on = false; o.fl.gmax = 0; return o;
}

int Vessel::dentro(int k) const {
    const VPart& p = parts[(size_t)k]; if (bodega(*p.def)) return -1; if (p.parent >= 0 && p.at.kind == AK::Inside && bodega(*parts[(size_t)p.parent].def)) return p.parent; const dvec3 c = p.ph.lateral ? p.at3({p.ph.depth * .5, 0, 0}) : p.at3({0, 0, p.L / 2});
    for (size_t i = 0; i < parts.size(); i++) { const VPart& s = parts[i]; if (!bodega(*s.def)) continue; const dvec3 q = rotInv(s.rot, c - s.pos); if (q.z > 0 && q.z < s.L && std::hypot(q.x, q.y) < .92 * radiusAt(*s.def, s.ph, q.z)) return (int)i; } return -1;
}
std::vector<int> Vessel::sepJoints(int k) const {
    const VPart& p = parts[(size_t)k]; std::vector<int> o; auto hijas = [&](auto f) { for (size_t i = (size_t)k + 1; i < parts.size(); i++) if (parts[i].parent == k) f((int)i, parts[i]); };
    if (p.def->x["radial"].b()) { if (p.parent >= 0 && p.flip) o.push_back(k); hijas([&](int i, const VPart& c) { if (!c.flip) o.push_back(i); }); return o; }   // suelta lo que cuelga de su cara
    bool arriba = !p.cfg.inv; if (p.parent >= 0 && (p.at.kind != AK::Stack ? !arriba : (p.ownNode() == 1) == arriba)) return {k}; hijas([&](int i, const VPart& c) { if (o.empty() && c.at.kind == AK::Stack && (c.parNode() == 1) == arriba) o.push_back(i); }); return !o.empty() ? o : p.parent >= 0 ? std::vector<int>{k} : o;
}
void Vessel::airForces(const AirState& A, const dvec3& u, dvec3& F, dvec3& M) {
    for (auto& p : parts) p.F = p.M = dvec3(0); w = dvec3(0); Env e; int k = nStep; nStep = 1; aero(e, A, u, 0); nStep = k; F = M = dvec3(0); for (auto& p : parts) { F += p.F; M += p.M + cross(p.com - com, p.F); p.F = p.M = dvec3(0); }
}

// ---------- Propelente ----------
double Vessel::propLeft(int k, int pr) const { double s = 0; const auto& g = groups[(size_t)parts[(size_t)k].group]; auto add = [&](const FlowGroup& q) { for (int t : q.tanks) if (parts[(size_t)t].ph.propId == pr) s += parts[(size_t)t].ox + parts[(size_t)t].fu; }; add(g); for (int f : g.feeders) add(groups[(size_t)f]); return s; }
double Vessel::propCap(int k, int pr) const { double s = 0; const auto& g = groups[(size_t)parts[(size_t)k].group]; auto add = [&](const FlowGroup& q) { for (int t : q.tanks) if (parts[(size_t)t].ph.propId == pr) s += parts[(size_t)t].ph.prop; }; add(g); for (int f : g.feeders) add(groups[(size_t)f]); return s; }
// Sale parejo para los dos lados, asi que no empuja. Los tanques de cabecera, que son los de posarse, quedan para el final.
double Vessel::ventea(double kg, int k) {
    double s = 0; for (int vez = 0; vez < 8 && kg - s > 1e-6; vez++) { int i = k; if (i < 0) { double m = 1e-3; for (size_t j = 0; j < parts.size(); j++) { const auto& p = parts[j]; if (p.dead || !p.is(PT::Tank) || p.ph.propId < 0) continue; const double h = (p.ox + p.fu) * (p.k.cabecera ? 1e-6 : 1); if (h > m) m = h, i = (int)j; } } if (i < 0 || i >= (int)parts.size()) break;
        auto& p = parts[(size_t)i]; const double h = p.ox + p.fu; if (h <= 0 || p.s.prop > 0) break; const double x = minv(kg - s, h); p.ox = maxv(0., p.ox - p.ox * x / h); p.fu = maxv(0., p.fu - p.fu * x / h); s += x; ventP = i; if (k >= 0) break; }
    if (s > 0) { const bool fija = held || rest || rail; const dvec3 c0 = com; massProps(!fija); if (fija) r += q * (com - c0); } return s;
}
double Vessel::drawProp(int k, int pr, double dm) {
    if (dm <= 0) return 1; const auto& G = groups[(size_t)parts[(size_t)k].group]; double of = propInfo(pr).of, wo = of > 0 ? of / (1 + of) : 0, wf = 1 - wo, need = dm; int cual = -1; auto no = [&](const VPart& p) { return p.ph.propId != pr || (cual >= 0 && p.is(PT::Tank) && (int)p.k.cabecera != cual); }; auto from = [&](const FlowGroup& g) {   // cual: 0 solo los tanques grandes, 1 solo los de cabecera
        double O = 0, F = 0, U = 0; for (int t : g.tanks) { VPart& p = parts[(size_t)t]; if (no(p)) continue; if (p.is(PT::Tank)) { O += p.ox; F += p.fu; } else U += p.fu; } double can = of > 0 ? minv(O / wo, F / wf) : F; double take = minv(need, can); if (take > 0) for (int t : g.tanks) { VPart& p = parts[(size_t)t]; if (no(p) || !p.is(PT::Tank)) continue; if (O > 0) p.ox = maxv(0., p.ox - take * wo * p.ox / O); if (F > 0) p.fu = maxv(0., p.fu - take * wf * p.fu / F); } need -= maxv(0., take);
        if (need > 1e-12 && U > 0) { double u = minv(need, U); for (int t : g.tanks) { VPart& p = parts[(size_t)t]; if (p.ph.propId == pr && !p.is(PT::Tank)) p.fu = maxv(0., p.fu - u * p.fu / U); } need -= u; } };
    for (int f : G.feeders) if (need > 1e-12) from(groups[(size_t)f]); const bool cab = cabecera(k, pr) > 0, antes = parts[(size_t)k].is(PT::Engine) && settle < .2 && !fl.ground; if (cab) cual = antes; if (need > 1e-12) from(G); if (cab && need > 1e-12) { cual = !antes; from(G); } return clampv(1 - need / dm, 0., 1.);   // los de cabecera se guardan para el final, salvo que lo de los grandes ande flotando
}
double Vessel::maxThrust(double pa) const { double s = 0; for (auto& p : parts) if (p.is(PT::Engine) && p.active && !p.dead) s += maxv(0., p.e.F * p.cfg.thr - pa * p.e.areaEff()); else if (p.tb >= 0 && p.thrust > 0) s += p.thrust; return s; }
bool Vessel::controllable() const { for (auto& p : parts) if (!p.dead) { if ((p.is(PT::Capsule) || p.is(PT::Rover)) && p.def->xn("trip") > 0 && p.cfg.crew != 0) return true; if (p.is(PT::Command) || (p.is(PT::Rover) && p.def->xn("trip") <= 0)) return true; /* la computadora tiene su pila propia: aunque no quede carga para nada mas, sigue escuchando */ } return false; }

// ---------- Etapas ----------
void Vessel::emit(Env& e, Ev t, int k, double size, const std::string& s) {
    if (!e.ev) return; const VPart& p = parts[(size_t)k]; dvec3 c = p.ph.lateral ? p.at3({p.ph.depth * .5, 0, 0}) : p.at3({0, 0, p.L / 2}); if (t == Ev::Ignite || t == Ev::Cutoff || t == Ev::Flameout) c = p.at3({0, 0, 0}); SimEvent o; o.type = t; o.vessel = id; o.uid = p.uid; o.body = body; dvec3 x = worldAt(c); o.pos = rotInv(e.rot, x); o.vel = rotInv(e.rot, velAt(c) - cross(e.om, x)); o.size = size > 0 ? size : p.D; o.t = e.t; o.text = s; e.ev->push_back(o);
}
void Vessel::ignite(VPart& p, Env& e) { if (p.tb >= 0 || p.fu <= 0 || p.dead) return; p.tb = 0; p.active = true; emit(e, Ev::Ignite, (int)(&p - parts.data()), p.s.de); }
void Vessel::fire(VPart& p, Env& e) {
    int k = (int)(&p - parts.data()); rest = false; tRest = 0; switch (p.def->type) {
    case PT::Engine: p.active = true; break; case PT::SolidS: case PT::SolidL: case PT::Hybrid: ignite(p, e); break;
    case PT::Escape: { // la torre se suelta con su propio motor; en un aborto se corta el separador que esta justo debajo de la capsula y se la lleva puesta
        ignite(p, e); if (!ctl.abort) { p.sep = true; break; } int j = -1; for (size_t i = 0; i < parts.size(); i++) if (parts[i].is(PT::Decoupler) && !parts[i].dead && !parts[i].def->x["radial"].b() && parts[i].pos.z < p.pos.z && (j < 0 || parts[i].pos.z > parts[(size_t)j].pos.z)) j = (int)i; if (j >= 0) parts[(size_t)j].sep = true; break; }
    case PT::WaterNozzle: if (!ws.on && ws.V > 0) { ws.on = true; emit(e, Ev::Ignite, k, .03); } break;
    case PT::Decoupler: case PT::Dispenser: if (p.dead) break; if (const int b = dentro(k); b >= 0) { parts[(size_t)b].want = 1; p.armed = true; } else p.sep = true; break;   // adentro de una bodega espera a que se abra la puerta
    case PT::Nose: if (bodega(*p.def)) p.want = p.want > .5 ? 0 : 1; break; case PT::Struct: if (p.corta()) p.sep = true; break; case PT::Fairing: p.sep = true; break; case PT::Chute: p.armed = true; emit(e, Ev::Info, k, 0, "armado"); break;
    case PT::Leg: p.want = 1; break; case PT::Panel: case PT::Antenna: case PT::Radiator: case PT::AirBrake: case PT::Airbag: p.want = p.want > .5 ? 0 : 1; break; case PT::Fts: for (size_t i = 0; i < parts.size(); i++) booms.push_back((int)i); break; case PT::Shield: p.want = 1; break; default: break; }
}
void Vessel::activate(int s, Env& e) { stage = s; for (size_t i = 0; i < parts.size(); i++) if (parts[i].stage == s) fire(parts[i], e); emit(e, Ev::Stage, 0, s); }

double Vessel::stepSize() const {
    if (rest || (held && !powered())) return 1. / 50; double h = len < 1 ? 1. / 300 : len < 4 ? 1. / 240 : len < 12 ? 1. / 160 : 1. / 100; if (ws.on && (ws.mw > 0 || ws.P > 1.02e5)) h = 1. / 1200; else if (wAero > 0) h = minv(h, .32 / wAero); if (nTouch) h = minv(h, 1. / 240); if (!powered() && !nTouch && fl.rho <= 0 && fl.agl > 2000) h = 1. / 25; return clampv(h, 1. / 1500, 1. / 25);
}

// ---------- Paso ----------
void Vessel::step(Env& e, double h) {
    const Body& B = ig::body(body); nStep++; size_t n = parts.size(); if (!n) return;
    if (held || rest) { q = normalize(e.rot * pinQ); r = e.rot * pinP + q * com; v = cross(e.om, r); w = rotInv(q, e.om); ctl.att = q; }   // el rumbo a mantener gira con el suelo hasta que se suelta
    else if (rail) { railS += railV * h; dvec3 o = pinP + railD * railS; q = normalize(e.rot * pinQ); r = e.rot * o + q * com; v = cross(e.om, r) + e.rot * (railD * railV); w = rotInv(q, e.om); ctl.att = q; if (railS >= railL) rail = false; }
    else { bool libre = coast; if (libre) { dvec3 a, b; if (kepler(B.mu, r, v, h, a, b)) { r = a; v = b; acc = dvec3(0); } else libre = false; } if (!libre) r += v * h + acc * (h * h / 2); coast = libre; dvec3 wm = w + alp * (h / 2); double a = length(wm) * h; if (a > 1e-12) q = normalize(q * dquat::axisAngle(wm * (h / a), a)); }
    double R = length(r), alt = R - B.radius; dvec3 up = r / R, gr = up * (-B.mu / (R * R)), pf = rotInv(e.rot, r); AirState air; if (B.atmTop > 0 && alt < B.atmTop) air = airAt(body, alt);
    bool fija = held || rail || rest; dvec3 vp = fija || coast ? v : v + acc * h; dvec3 wsave = w; if (!fija) w = w + alp * h; dvec3 va = cross(e.om, r); if (air.rho > 0) { double ag = fl.agl > 0 ? minv(alt, fl.agl) : alt; dvec3 wd = windAt(body, maxv(ag, 0.), e.t, e.wx.wind, e.wx.dir); va += e.rot * (enuBasis(pf / R) * wd); } dvec3 u = rotInv(q, vp - va); lastU = u;
    for (auto& p : parts) { p.F = dvec3(0); p.M = dvec3(0); } wAero = 0; if (rest && !powered() && !ws.on) { aFelt = aInst = rotInv(q, -gr); curThrust = 0; if (nStep % 8 == 0) { heatStep(e, air, u, h * 8); deploys(e, h * 8); } if (nStep % 5 == 0) instruments(e); if (length(ctl.rot) > .1 || ctl.thr > 0) { for (auto& p : parts) if (p.is(PT::Engine) && p.active) rest = false, tRest = 0; } if (std::fabs(ctl.drive) > .02 && charge > 0) for (auto& c : touch) if (c.kind == 2) { rest = false; tRest = 0; break; } return; }
    dvec3 vk = v; v = vp; control(e, h); engines(e, air, h); if (ws.on) waterStep(e, air.p, h); if (air.rho > 1e-12) { aero(e, air, u, h); chutes(e, air, u, h); } if (!fija) contacts(e, h); v = vk;
    dvec3 F(0), M(0); for (auto& p : parts) { F += p.F; M += p.M + cross(p.com - com, p.F); } double m = mass; trim = fija || nTouch ? dvec3(0) : trim + (mctl - M - trim) * minv(1., h / .05); bool sigue = air.rho <= 1e-12 && length2(F) < 1e-18 * m * m && !fija;
    if (held) { // la plataforma sostiene lo que falte
        aFelt = rotInv(q, -gr); dvec3 need = aFelt * m - F; int k = 0; double z = 1e9; static thread_local std::vector<char> lado; lado.assign(n, 0); for (size_t i = 0; i < n; i++) { lado[i] = parts[i].onSide || (parts[i].parent >= 0 && lado[(size_t)parts[i].parent]); if (!parts[i].is(PT::Engine) && !parts[i].is(PT::Fin) && !parts[i].is(PT::Leg) && !parts[i].is(PT::JetVane) && !lado[i] && parts[i].pos.z < z) { z = parts[i].pos.z; k = (int)i; } } VPart& pie = parts[(size_t)k]; pie.F += need; pie.M -= M + cross(pie.com - com, need); alp = dvec3(0);   /* las mordazas tambien aguantan el vuelco del viento: si no, lo pagaba la union mas fina de arriba */   /* se agarra de la columna del medio, no de la cola de un acelerador */  if (release && powered() && curThrust > 1.03 * m * B.mu / (R * R)) { bool ok = true; for (auto& p : parts) if (p.is(PT::Engine) && p.active && p.es == ES::Start && p.thr < .9 * maxv(p.e.thrMin, ctl.thr * p.cfg.thr)) ok = false; if (ok) { held = false; release = false; acc = q * (F / m) + gr; alp = Iinv * M; if (t0 < 0) t0 = e.t; emit(e, Ev::Liftoff, k, len); } } }
    else if (rail) { dvec3 d = rotInv(q, e.rot * railD); double a = dot(F, d) / m + dot(gr, e.rot * railD); if (railS <= 0 && a < 0) a = 0, railV = 0; else if (t0 < 0 && a > 0) { t0 = e.t; emit(e, Ev::Liftoff, 0, len); } railV = maxv(0., railV + a * h); aFelt = d * ((dot(F, d)) / m); if (railV <= 0) aFelt = rotInv(q, -gr); acc = q * (F / m) + gr; dvec3 rd = e.rot * railD; acc = rd * dot(acc, rd); alp = dvec3(0); }
    else { aFelt = F / m; dvec3 a1 = q * aFelt + gr, b1 = Iinv * (M - cross(w, I * w)); w = wsave + (alp + b1) * (h / 2); if (!coast) v += (acc + a1) * (h / 2); acc = sigue ? dvec3(0) : a1; if (coast && !sigue) acc = a1; coast = sigue; alp = b1; double wm = length(w); if (wm > 150) w = w * (150 / wm); if (t0 < 0 && curThrust > 0 && !nTouch) t0 = e.t; }
    double ax = aFelt.z; if (ax <= 8e-4 && settle < .6 && w.x * w.x + w.y * w.y > 1e-5) for (auto& p : parts) if (p.is(PT::Engine) && p.active && !p.dead) { ax += (w.x * w.x + w.y * w.y) * .7 * (com.z - p.pos.z); break; }   // dando vueltas, el propelente se va hacia el extremo mas lejano del centro de masa
    bool asienta = ax > 8e-4; settle += ((asienta ? 1. : 0.) - settle) * minv(1., h / (asienta ? clampv(.05 / std::sqrt(ax), .4, 1.8) : 4)); for (auto& p : parts) if (p.is(PT::Tank) && p.def->x["diafragma"].b()) { settle = maxv(settle, .6); break; }
    aInst += (aFelt - aInst) * minv(1., h / .03); loads(e, h); if (nStep % 4 == 0) { heatStep(e, air, u, h * 4); deploys(e, h * 4); } massProps(!fija); if (fija) { r = (rail ? e.rot * (pinP + railD * railS) : e.rot * pinP) + q * com; v = cross(e.om, r) + (rail ? e.rot * (railD * railV) : dvec3(0)); } if (nStep % 3 == 0) instruments(e);
    // dormir cuando queda quieto en el suelo
    if (!fija && nTouch >= 2 && !powered() && !ws.on) { dvec3 rel = v - cross(e.om, r); bool chute = false; for (auto& p : parts) if (p.is(PT::Chute) && p.dep > .03 && p.dep < 1) chute = true; const dvec3 arr = normalize(r); const bool parada = fl.water && std::fabs(dot(q * ZZ, arr)) > .8 && fl.alt > maxv(radius * .3, .3); if (parada && length(w - rotInv(q, e.om)) < .02) w += rotInv(q, normalize(cross(arr, std::fabs(arr.z) < .9 ? ZZ : dvec3(1, 0, 0))) * (.03 * minv(1., h * 2)));   /* un cohete parado en el agua no se queda como una boya: una ola lo tumba */
        if (length(rel) < .06 && length(w - rotInv(q, e.om)) < .03 && !chute && !parada) { tRest += h; if (tRest > 1.2) { rest = true; for (auto& t : rcs) t.on = 0; pinQ = normalize(e.rot.conj() * q); pinP = rotInv(e.rot, origin()); acc = alp = dvec3(0); } } else tRest = 0; } else tRest = 0;
}

void Vessel::instruments(const Env& e) {
    const Body& B = ig::body(body); double R = length(r); dvec3 up = r / R, rel = v - cross(e.om, r), pf = rotInv(e.rot, r); Flight& f = fl; f.alt = R - B.radius; f.up = up; dirGeo(pf, f.lat, f.lon); if (e.t - groundT > (f.agl < 300 ? .05 : f.agl < 5000 ? .3 : 1.) || groundT > e.t) { groundR = Terrain::get().surfaceAlt(body, pf / R); groundT = e.t; } f.agl = f.alt - groundR; f.speed = length(rel); f.vs = dot(rel, up); f.hs = std::sqrt(maxv(0., f.speed * f.speed - f.vs * f.vs)); f.ospeed = length(v); AirState a; if (B.atmTop > 0 && f.alt < B.atmTop) a = airAt(body, f.alt); f.rho = a.rho; f.press = a.p; double V = length(lastU); f.mach = a.a > 0 ? V / a.a : 0; f.q = .5 * a.rho * V * V; f.aoa = V > 1 && a.rho > 1e-9 ? std::acos(clampv(lastU.z / V, -1., 1.)) : 0;
    f.gload = length(aInst) / 9.80665; f.thrust = curThrust; f.twr = curThrust / (mass * B.mu / (R * R)); f.met = t0 >= 0 ? e.t - t0 : 0; if (t0 >= 0 && !rest) { f.gmax = maxv(f.gmax, f.gload); f.qmax = maxv(f.qmax, f.q); f.vmax = maxv(f.vmax, f.speed); f.altmax = maxv(f.altmax, f.alt); } double T = 0; for (auto& p : parts) T = maxv(T, p.T); f.tmax = maxv(f.tmax, T); f.heat = T; f.ground = nTouch > 0 || rest || held || (rail && railS <= 0);
    dmat3 E = enuBasis(pf / R); dvec3 nf = tmul(E, rotInv(e.rot, nose())); f.pitch = std::asin(clampv(nf.z, -1., 1.)); f.heading = wrapTau(std::atan2(nf.x, nf.y)); dvec3 xf = tmul(E, rotInv(e.rot, q * dvec3(1, 0, 0))), side = normalize(cross(nf, dvec3(0, 0, 1))); f.roll = std::atan2(-dot(xf, cross(side, nf)), dot(xf, side));   // positivo: el ala derecha (+X) baja
}

} // namespace ig

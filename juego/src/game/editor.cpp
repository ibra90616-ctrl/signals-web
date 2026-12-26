#include "game/editor.h"

namespace ig {

extern bool gOpenLibrary;
static const dvec3 X0(1, 0, 0), Y0(0, 1, 0), Z0(0, 0, 1);
// Los tres talleres: banco del garaje, taller y edificio de ensamblaje. base: donde apoya el cohete; caja: hasta donde puede ir la camara.
struct Room { const char* mesh; dvec3 base; double maxL, maxD; dvec3 lo, hi; double cd; vec3 lamp; double target; };
static const Room ROOMS[3] = {{"garaje_interior", {0, .55, .92}, 1.62, .55, {-2.6, -2.9, .25}, {2.6, 2.4, 2.45}, .55, {1, .93, .80}, .6}, {"taller_interior", {0, 0, .02}, 12.6, 3.4, {-16, -13, .3}, {16, 11.5, 13.2}, 26, {1, .97, .90}, .6}, {"ensamblaje_interior", {0, 0, .02}, 146, 26, {-44, -40, .6}, {44, 40, 146}, 900, {1, .98, .94}, .5}};

// ---------- Entrar y salir ----------
void Editor::enter() {
    if (cats.empty()) { cats.resize(Catalog::get().cats.size()); for (auto& d : Catalog::get().parts) if (d.type != PT::Launcher) cats[(size_t)d.cat].push_back(&d); } if (c.parts.empty()) c.name = T("Mi cohete", "My rocket"); c.layout(); setEnv(envFor()); fit(true); changed(); lib = gOpenLibrary; gOpenLibrary = false; Audio::get().stopWorld(); Audio::get().music(Audio::Track::Workshop); Fx::get().reset(); autoSt = true; { Craft k = c; k.autoStage(); for (size_t i = 0; i < k.parts.size(); i++) if (k.parts[i].stage != c.parts[i].stage) { autoSt = false; break; } } for (int i = 0; i < (int)cats.size(); i++) if (!c.parts.empty() && c.parts[0].def->cat == i) cat = i; brush = Paint();
}
void Editor::leave() { if (holding) cancel(); std::string s = c.save().dump(0); if (S.on) A.extra.set("diseno", c.save()); else if (!A.test) fs::writeAtomic(fs::userDir() + "taller.json", s.data(), s.size()); }
void Editor::back() { if (setts) setts = false; else if (lib) lib = false; else if (launch) launch = false; else if (lab) lab = false; else if (holding) cancel(); else if (cutOn_) cutMode(false); else if (painting) painting = false; else if (sel) sel = 0; else if (S.on) { S.save(); A.go(makeStory()); } else A.go(makeMenu()); }
int Editor::envFor() const { dvec3 lo, hi; c.bounds(lo, hi); if (c.parts.empty()) return env >= 0 ? env : 0; double L = hi.z - lo.z, D = maxv(hi.x - lo.x, hi.y - lo.y); int l = c.level(), e = 0; for (e = 0; e < 2; e++) if (L < ROOMS[e].maxL && D < ROOMS[e].maxD && (e > 0 || l <= 2)) break; return maxv(e, l >= 4 ? 2 : l == 3 ? 1 : 0); }
void Editor::setEnv(int e) { if (e == env) return; env = e; probe = true; Renderer::get().resetHistory(); }
// Camara que mira a T desde la distancia cam: la pared no deja alejarse mas, y entonces se abre el lente.
View Editor::viewAt(const dvec3& T, double cam) const {
    const Room& Rm = ROOMS[maxv(0, env)]; View v; v.fov = 38 * DEG; v.zn = clampv(cam * .01, .008, .2); v.up = Z0; dvec3 T0 = T; const dvec3 dir(std::cos(yaw) * std::cos(pitch), std::sin(yaw) * std::cos(pitch), std::sin(pitch)); double dd = cam; for (int k = 0; k < 3; k++) { double p = (&T0.x)[k], q = (&dir.x)[k], l = (&Rm.lo.x)[k], h = (&Rm.hi.x)[k]; p = clampv(p, l, h); if (q > 1e-6) dd = minv(dd, (h - p) / q); else if (q < -1e-6) dd = minv(dd, (l - p) / q); } v.pos = T0 + dir * maxv(.05, dd); v.fwd = -dir; if (dd < cam) v.fov = 2 * std::atan(std::tan(19 * DEG) * minv(cam / maxv(.05, dd), 4.6)); return v;
}
// Distancia para que el cohete entre entero entre los paneles, con el lente normal de 38 grados.
static double fitDist(const dvec3& lo, const dvec3& hi) { return maxv((hi.z - lo.z) * 1.72, maxv(hi.x - lo.x, hi.y - lo.y) * 1.9) + .25; }
void Editor::fit(bool now) {
    dvec3 lo, hi; c.bounds(lo, hi); if (c.parts.empty()) { lo = dvec3(-.15); hi = dvec3(.15, .15, .5); if (env == 1) hi = {.8, .8, 3}; if (env == 2) hi = {3, 3, 20}; } tgtW = (lo + hi) * .5; distW = clampv(fitDist(lo, hi), .35, 400.); fitT = 1; if (now) { const bool alto = env == 2 && hi.z - lo.z > 25; pitch = alto ? .02 : .16; yaw = alto ? -.74 : -1.1; }
    { // ajuste fino: que el cohete ocupe justo el lugar libre entre los paneles, con la camara como va a quedar
        const Ui& u = Ui::get(); const Room& Rm = ROOMS[maxv(0, env)]; const dvec3 Of = Rm.base + dvec3(0, 0, c.parts.empty() ? 0 : -lo.z + (env == 0 ? .015 : env == 1 ? .25 : 1.2)); const double x0 = LW + 2 * GAP + 14, x1 = u.W - RW - 2 * GAP - 14, y0 = TOPH + 2 * GAP + 12, y1 = u.H - BOTH - 2 * GAP - 12;
        if (x1 > x0 && y1 > y0) for (int it = 0; it < 24; it++) { const View v = viewAt(Of + tgtW, distW); const dvec3 f = normalize(v.fwd), r = v.right(), up = cross(r, f); const double t = std::tan(v.fov / 2); double a = 1e9, b = -1e9, l = 1e9, q = -1e9, cerca = 1e9; for (int k = 0; k < 8; k++) { const dvec3 d = Of + dvec3(k & 1 ? hi.x : lo.x, k & 2 ? hi.y : lo.y, k & 4 ? hi.z : lo.z) - v.pos; const double z = dot(d, f); cerca = minv(cerca, z); const double sx = (dot(d, r) / (maxv(z, 1e-3) * t) * u.H / u.W * .5 + .5) * u.W, sy = (.5 - dot(d, up) / (maxv(z, 1e-3) * t) * .5) * u.H; a = minv(a, sy); b = maxv(b, sy); l = minv(l, sx); q = maxv(q, sx); }
            if (cerca < v.zn * 2) { distW *= 1.4; continue; } const double k = maxv((b - a) / (y1 - y0), (q - l) / (x1 - x0)), mpp = 2 * length(Of + tgtW - v.pos) * t / u.H, dy = (a + b) * .5 - (y0 + y1) * .5; distW = clampv(distW * std::pow(clampv(k, .5, 2.), .8), .3, 600.); tgtW.z -= dy * mpp * .8; if (std::fabs(k - 1) < .01 && std::fabs(dy) < 3) break; } }
    if (now) { tgt = tgtW; camD = distW; fitT = 0; oz = -lo.z; }
}
void Editor::changed() { ver_++; c.layout(); if (autoSt) c.autoStage(); dirty = true; dirtyT = .12; int e = envFor(); if (e > env) { setEnv(e); fit(); A.toast(e == 1 ? T("Pasaste al taller: acá entran cohetes de hasta 12 m", "Moved to the workshop: rockets up to 12 m fit here") : T("Pasaste al edificio de ensamblaje: entran cohetes de hasta 146 m", "Moved to the assembly building: rockets up to 146 m fit here"), "building-2"); } }
void Editor::push(u32 k) { if (k && k == lastU && A.clock - lastUT < 1.2) { lastUT = A.clock; return; } lastU = k; lastUT = A.clock; undo_.push_back({c, loose, autoSt}); if (undo_.size() > 80) undo_.erase(undo_.begin()); redo_.clear(); }
void Editor::doUndo(bool r) { auto &a = r ? redo_ : undo_, &b = r ? undo_ : redo_; if (a.empty()) return; b.push_back({c, loose, autoSt}); c = a.back().c; loose = a.back().l; autoSt = a.back().a; a.pop_back(); holding = false; lastU = 0; if (c.index(sel) < 0) sel = 0; bool as = autoSt; autoSt = false; changed(); autoSt = as; }

// ---------- Vista y punteria ----------
dvec3 Editor::ray(vec2 m) const { const Ui& u = Ui::get(); dvec3 f = normalize(view.fwd), r = view.right(), up = cross(r, f); double t = std::tan(view.fov / 2), x = (m.x / u.W * 2 - 1) * t * u.W / u.H, y = (1 - m.y / u.H * 2) * t; return normalize(f + r * x + up * y); }
bool Editor::project(const dvec3& p, vec2& s) const { const Ui& u = Ui::get(); dvec3 f = normalize(view.fwd), r = view.right(), up = cross(r, f), d = p - view.pos; double z = dot(d, f), t = std::tan(view.fov / 2); if (z < view.zn) return false; s = {(float)((dot(d, r) / (z * t) * u.H / u.W * .5 + .5) * u.W), (float)((.5 - dot(d, up) / (z * t) * .5) * u.H)}; return true; }
bool Editor::hidden(const CraftPart& p) const { return xray && (p.def->type == PT::Fairing || p.def->type == PT::Interstage || p.def->type == PT::Skirt); }
int Editor::pick(const dvec3& ro, const dvec3& rd, double& t, dvec3& lp, int* il) const {
    int b = -1; t = 1e30; if (il) *il = -1; dvec3 o = ro - O; for (size_t i = 0; i < c.parts.size(); i++) { if (hidden(c.parts[i])) continue; double u; dvec3 l; if (hitPart(refOf(c.parts[i], {}, {}), o, rd, u, l) && u < t) { t = u; lp = l; b = (int)i; } }
    if (il) for (size_t k = 0; k < loose.size(); k++) for (size_t i = 0; i < loose[k].parts.size(); i++) { double u; dvec3 l; if (hitPart(refOf(loose[k].parts[i], {}, {}), o, rd, u, l) && u < t) { t = u; lp = l; b = (int)i; *il = (int)k; } } return b;
}

// ---------- Llevar piezas en la mano ----------
std::vector<int> Editor::sibs(const Craft& k, int i) const { std::vector<int> v; if (i < 0 || i >= (int)k.parts.size()) return v; int s = k.parts[(size_t)i].sym; if (!s) return {i}; for (size_t a = 0; a < k.parts.size(); a++) if (k.parts[a].sym == s) v.push_back((int)a); return v; }
static Craft extract(const Craft& c, int i) { // subarbol como cohete aparte; la raiz queda en el origen
    Craft h; h.parts.clear(); h.nextUid = c.nextUid; h.nextSym = c.nextSym; std::vector<int> s = c.subtree(i); std::unordered_map<int, int> m; for (size_t k = 0; k < s.size(); k++) m[s[k]] = (int)k; for (int k : s) { CraftPart p = c.parts[(size_t)k]; p.parent = k == i ? -1 : m[p.parent]; h.parts.push_back(p); } h.parts[0].at = Attach(); h.parts[0].sym = 0; h.layout(); return h;
}
void Editor::take(const PartDef& d) {
    if (S.on && !S.partOk(d)) { A.toast(S.partWhy(d), "lock", th::warn, 4); A.sound(Snd::UiError, .6f); return; }
    held = Craft(); held.parts.clear(); held.add(d.id, -1, {}); held.parts[0].paint = brush; if (d.type == PT::Chute) held.parts[0].paint.c[2] = 0xe8641c; held.layout(); holding = fresh = true; dragging = true; moved = false; snap = Snap(); turn = dquat(); heldK = 1; sel = 0; painting = cutOn_ = false; pressAt = Ui::get().mouse; hold = 0; A.sound(Snd::PartPick);
}
void Editor::grab(int uid, bool copy) {
    cutOn_ = false;
    int i = c.index(uid); if (i < 0) { for (size_t k = 0; k < loose.size(); k++) { int j = loose[k].index(uid); if (j < 0) continue; push(); held = extract(loose[k], j); if (!copy) { if (j == 0) loose.erase(loose.begin() + (long)k); else { loose[k].remove(j); loose[k].layout(); } } holding = true; fresh = copy; break; } if (!holding) return; }
    else {
        push(); held = extract(c, i); if (!copy) { auto s = sibs(c, i); std::vector<int> u; int n = 0; for (int k : s) { u.push_back(c.parts[(size_t)k].uid); if (c.parts[(size_t)k].parent == c.parts[(size_t)i].parent) n++; } if (c.parts[(size_t)i].at.kind == AK::Surface) symN = maxv(1, n); for (int k : u) { int j = c.index(k); if (j >= 0) c.remove(j); } changed(); } holding = true; fresh = false;
    }
    dragging = true; moved = true; snap = Snap();   // el encastre de la vez anterior apunta a piezas que quiza ya no estan
    turn = dquat(); heldK = 1; sel = 0; pressAt = Ui::get().mouse; hold = 0; if (copy) for (auto& p : held.parts) p.sym = p.sym ? p.sym : 0; A.sound(Snd::PartPick);
}
void Editor::cancel() { bool f = fresh; holding = false; if (!f) doUndo(false); if (!redo_.empty() && !f) redo_.pop_back(); A.sound(Snd::UiBack); }
void Editor::removePart(int uid) { int i = c.index(uid); if (i < 0) { for (size_t k = 0; k < loose.size(); k++) if (int j = loose[k].index(uid); j >= 0) { push(); if (j == 0) loose.erase(loose.begin() + (long)k); else { loose[k].remove(j); loose[k].layout(); } } return; } push(); std::vector<int> u; for (int k : sibs(c, i)) u.push_back(c.parts[(size_t)k].uid); for (int k : u) { int j = c.index(k); if (j >= 0) c.remove(j); } sel = hov = 0; changed(); A.sound(Snd::PartDelete); }

bool Editor::nodeFree(const Craft& k, int i, int n, bool shell) const {
    for (auto& q : k.parts) if (q.parent == i && (q.at.kind == AK::Stack || q.at.kind == AK::Inside || q.at.kind == AK::Side) && q.at.pn == n && isShell(*q.def) == shell) return false;
    const CraftPart& P = k.parts[(size_t)i]; if (P.parent >= 0 && P.at.kind == AK::Stack && P.at.cn == n) { bool ps = isShell(*k.parts[(size_t)P.parent].def); if (ps == shell && !(isShell(*P.def))) return false; if (ps == shell && isShell(*P.def)) return false; if (!ps && !shell) return false; } return true;
}
// Pieza en la mano con el tamano que le toca en ese lugar.
Craft Editor::sized(const Snap& s) const {
    Craft h = held; CraftPart& r = h.parts[0]; const PartDef& d = *r.def; if (fresh && h.parts.size() == 1) {
        double D = d.d[2]; if (autoSize && s.ok && s.D > 0) { if (s.node) { bool keep = d.type == PT::Engine || d.type == PT::SolidS || d.type == PT::Hybrid || d.type == PT::Satellite || d.type == PT::Rover || d.type == PT::Wheel || d.type == PT::Generator || d.type == PT::Chute || d.type == PT::Command || d.type == PT::LifeSupport || d.type == PT::Dock; D = s.slots.size() ? s.D : keep ? minv(d.d[2], s.D * (d.type == PT::Engine ? .96 : 1)) : s.D; if (d.type == PT::WaterNozzle || d.type == PT::WaterCoupler) D = d.d[2]; }
            else { static const double REF[6] = {.108, .03, .102, 2.2, 3.7, 5}; double q = s.D / REF[clampv(d.level, 0, 5)]; D = d.d[2] * (q < .72 || q > 1.5 ? clampv(q, .12, 3.2) : 1); } }
        D = clampv(D * heldK, d.d[0], d.d[1]); double k = D / d.d[2]; bool fixL = d.type == PT::Tube || d.type == PT::Bottle; r.D = D; r.L = clampv(d.l[2] * (fixL ? 1 : k), d.l[0], d.l[1]); r.D2 = d.cone() ? clampv(d.d2 * k, d.d[0], d.d[1]) : r.D2; if (d.type == PT::EnginePlate) { r.cfg.nc = maxv(1, r.cfg.nc); r.D2 = r.D * .28; }
    } else if (heldK != 1 && h.parts.size() == 1) { r.D = clampv(r.D * heldK, d.d[0], d.d[1]); r.L = clampv(r.L * heldK, d.l[0], d.l[1]); } h.layout(); return h;
}
Snap Editor::findSnap(const dvec3& ro, const dvec3& rd, vec2 m) {
    Snap s; const PartDef& h = *held.parts[0].def; if (c.parts.empty()) { s.ok = true; s.target = -1; return s; } const bool shell = isShell(h); auto hn = partNodes(held.parts[0]); const bool canB = hn[0].on, canT = hn[1].on; double bd = 1e9; Ui& u = Ui::get();
    for (size_t i = 0; i < c.parts.size(); i++) {
        const CraftPart& P = c.parts[i]; if (hidden(P) && !isShell(*P.def)) continue; auto N = partNodes(P); for (size_t k = 0; k < N.size(); k++) {
            const Node& n = N[k]; if (!n.on) continue; bool eng = h.type == PT::Engine || h.type == PT::SolidL, stk = h.stack(); int cn = -1; AK kind = AK::Stack; if (n.kind == NK::Top) cn = canB ? 0 : canT ? 1 : -1; else if (n.kind == NK::Bottom) cn = canT ? 1 : canB && (h.type == PT::WaterNozzle) ? 0 : canB ? 0 : -1; else if (n.kind == NK::Slot) { if (!eng) continue; cn = 1; } else if (n.kind == NK::Inside) { if (h.type != PT::SolidS && h.type != PT::Hybrid) continue; cn = 1; kind = AK::Inside; } else { if (!stk && !sideAxial(h)) continue; cn = 0; kind = AK::Side; }
            if (cn < 0 || (!stk && kind == AK::Stack && h.rad == 1)) continue; if (h.type == PT::WaterNozzle && n.kind != NK::Bottom) continue; if (h.type == PT::SolidS && n.kind == NK::Top) continue; if (h.type == PT::Engine && n.kind == NK::Top) continue; if (!nodeFree(c, (int)i, (int)k, shell)) continue; if (n.kind == NK::Bottom && P.def->type == PT::EnginePlate && eng) continue;
            dvec3 w = O + P.pos + P.rot * n.pos; vec2 q; if (!project(w, q)) continue; double px = n.d / maxv(.01, length(w - view.pos)) / (2 * std::tan(view.fov / 2)) * u.H, th = clampv(px * .55, 44., 190.), dd = length(q - m) / (n.kind == NK::Slot ? .7 : 1); if (dd > th || dd >= bd) continue; bd = dd; s = Snap(); s.ok = s.node = true; s.target = (int)i; s.D = n.d; s.at.kind = kind; s.at.pn = (int)k; s.at.cn = cn; if (kind == AK::Side) s.at.frac = .5;
            if (n.kind == NK::Slot && !u.in->down[key::LAlt]) for (size_t z = 0; z < N.size(); z++) if (N[z].kind == NK::Slot && nodeFree(c, (int)i, (int)z, shell)) s.slots.push_back((int)z);
        }
    }
    double t; dvec3 lp; int i = pick(ro, rd, t, lp); if (i < 0 && !s.ok) for (float R : {12.f, 24.f, 38.f, 54.f}) { if (i >= 0 || (R > 30 && !h.surf())) break; for (int k = 0; k < 16 && i < 0; k++) { double a = k * TAU / 16; i = pick(ro, ray(m + vec2((float)std::cos(a), (float)std::sin(a)) * R), t, lp); } }   /* al lado de un tubo fino tambien vale */ if (i < 0) return s; const CraftPart& P = c.parts[(size_t)i]; bool side = !P.ph.lateral && lp.z > P.L * .002 && lp.z < P.L * .998; bool surf = h.surf() && h.type != PT::Launcher, wrap = !surf && h.stack() && !shell && (h.type == PT::Tank || h.type == PT::SolidL || h.type == PT::Tube || h.type == PT::Struct) && P.def->level >= 3 && side;
    if (!surf && !wrap) return s; if (s.ok && bd < 60 && !(surf && h.rad == 1)) return s; if (P.ph.lateral && h.rad != 1) return s; if (P.def->type == PT::Engine && h.type != PT::Rcs) return s;
    Snap q; q.ok = true; q.target = i; q.D = 2 * maxv(P.ph.rb, P.ph.rt); q.wrap = wrap; Attach& a = q.at; a.kind = AK::Surface; a.pn = 0; a.z = P.ph.lateral ? lp.z : lp.z; a.az = std::atan2(lp.y, lp.x); a.frac = .5; Craft hh = sized(q); double hl = hh.parts[0].L;
    if (snapAng && !P.ph.lateral) { double st0 = PI / 12; a.az = std::round(a.az / st0) * st0; bool ax = h.rad == 1 || sideAxial(h); double z0 = hl / 2, z1 = P.L - hl / 2, tol = minv(maxv(P.L * .06, hl * .22), P.L * .25); if (wrap) { z0 = minv(P.L * .3, hl * .3); z1 = P.L * .7; } if (ax && z1 > z0) { for (double g : {z0, P.L / 2, z1}) if (std::fabs(a.z - g) < tol) a.z = g; } else if (ax && std::fabs(z1 - z0) < P.L * .5) a.z = P.L / 2; else { double g = P.L / 24; a.z = std::round(a.z / g) * g; } for (auto& o : c.parts) if (o.parent == i && o.at.kind == AK::Surface && o.def == held.parts[0].def && std::fabs(o.at.z - a.z) < tol * .7) a.z = o.at.z; }
    return q;
}
void Editor::merge(Craft& t, const Craft& h0, const Snap& s, std::vector<int>* added) const {
    if (h0.parts.empty() || s.target >= (int)t.parts.size()) return; Craft h = h0; Attach at = s.at; if (s.target < 0) { h.parts[0].at = Attach(); h.parts[0].at.turn = turn; h.parts[0].parent = -1; } else if (std::fabs(turn.w) < 1 - 1e-9) at.turn = turn;
    if (s.wrap) { const PartDef* d = Catalog::get().find("separador_radial"); double R = s.D / 2, k = clampv(R / 1.85, .15, 3.); Craft w; w.nextUid = h.nextUid; w.parts.clear(); w.add(d->id, -1, {}, clampv(d->d[2] * k, d->d[0], d->d[1]), clampv(d->l[2] * k, d->l[0], d->l[1])); w.parts[0].paint = h.parts[0].paint; for (auto p : h.parts) { p.parent = p.parent < 0 ? 0 : p.parent + 1; w.parts.push_back(p); } Attach a; a.kind = AK::Side; a.pn = 2; a.frac = clampv(.32, 0., 1.); w.parts[1].at = a; h = w; }
    std::vector<Attach> as; if (s.target < 0) as.push_back(h.parts[0].at); else if (!s.slots.empty()) for (int k : s.slots) { at.pn = k; as.push_back(at); } else if (at.kind == AK::Surface && !t.parts[(size_t)s.target].ph.lateral && symN > 1) { for (int k = 0; k < symN; k++) { Attach q = at; if (mirror && symN == 2) q.az = k ? -at.az : at.az; else q.az = at.az + TAU * k / symN; as.push_back(q); } } else as.push_back(at);
    std::vector<int> ps = s.target < 0 ? std::vector<int>{-1} : sibs(t, s.target); size_t copies = as.size() * ps.size(); std::unordered_map<int, int> gs; t.nextUid = maxv(t.nextUid, h.nextUid); t.nextSym = maxv(t.nextSym, h.nextSym);
    for (int par : ps) for (size_t k = 0; k < as.size(); k++) { int base = (int)t.parts.size(); for (size_t j = 0; j < h.parts.size(); j++) { CraftPart p = h.parts[j]; p.uid = t.nextUid++; p.parent = j ? p.parent + base : par; if (!j) { p.at = as[k]; if (s.target < 0) p.at = h.parts[0].at; if (mirror && symN == 2 && k == 1) p.mirror = !p.mirror; } int g = p.sym ? p.sym : copies > 1 ? -(int)j - 1 : 0; if (g) { auto it = gs.find(g); if (it == gs.end()) it = gs.emplace(g, t.nextSym++).first; p.sym = it->second; } p.target = -1; t.parts.push_back(p); if (added) added->push_back(base + (int)j); } }
}
void Editor::drop() {
    bool keep = Ui::get().in->shift() && fresh; if (snap.ok && snap.target < (int)c.parts.size() && (snap.target >= 0 || c.parts.empty())) { const std::vector<facil::Corte> antes = facil::cortes(c); if (fresh) push(); Craft h = sized(snap); std::vector<int> ad; merge(c, h, snap, &ad); int first = ad.empty() ? 0 : c.parts[(size_t)ad[0]].uid; if (!autoSt) { Craft k = c; k.layout(); k.autoStage(); for (int i : ad) c.parts[(size_t)i].stage = k.parts[(size_t)i].stage; } changed(); { dvec3 lo, hi; c.bounds(lo, hi); double need = fitDist(lo, hi); if (c.parts.size() == ad.size() || need > maxv(camD, distW) * 1.04) fit(); } sel = first; A.sound(Snd::PartSnap); cutAuto(antes); }
    else { if (fresh) push(); Craft h = sized(snap); h.parts[0].at.off = tgtDrop(); h.parts[0].at.turn = turn; h.layout(); for (auto& p : h.parts) p.uid = c.nextUid++; loose.push_back(h); A.sound(Snd::PartDrop); }
    if (keep) { hold = 0; dragging = false; } else holding = false;
}
void Editor::reroot(int uid) {
    int i = c.index(uid); if (i <= 0) return; push(); std::vector<int> path{i}; while (c.parts[(size_t)path.back()].parent >= 0) path.push_back(c.parts[(size_t)path.back()].parent); for (size_t k = 0; k + 1 < path.size(); k++) if (c.parts[(size_t)path[k]].at.kind != AK::Stack || c.parts[(size_t)path[k]].sym) { undo_.pop_back(); A.toast(T("Solo se puede usar como raíz una pieza de la pila central", "Only a part of the central stack can be the root"), "triangle-alert", th::warn); return; }
    std::vector<Attach> ats; for (size_t k = 0; k + 1 < path.size(); k++) ats.push_back(c.parts[(size_t)path[k]].at); dvec3 pos = c.parts[(size_t)i].pos; dquat rot = c.parts[(size_t)i].rot; for (size_t k = 0; k + 1 < path.size(); k++) { auto& up = c.parts[(size_t)path[k + 1]]; up.parent = path[k]; Attach a; a.kind = AK::Stack; a.pn = ats[k].cn; a.cn = ats[k].pn; a.twist = -ats[k].twist; up.at = a; } auto& r = c.parts[(size_t)i]; r.parent = -1; r.at = Attach(); r.at.off = pos; r.at.turn = rot;
    std::vector<int> ord = c.subtree(i); std::vector<int> m(c.parts.size(), -1); std::vector<CraftPart> n; for (int k : ord) { m[(size_t)k] = (int)n.size(); n.push_back(c.parts[(size_t)k]); } for (auto& p : n) if (p.parent >= 0) p.parent = m[(size_t)p.parent]; if (n.size() == c.parts.size()) c.parts = n; changed(); A.sound(Snd::PartRotate);
}

// ---------- Cuadro a cuadro ----------
dvec3 Editor::tgtDrop() const { dvec3 r = ray(Ui::get().mouse), f = normalize(view.fwd), p = O + tgt; double t = dot(p - view.pos, f) / maxv(.05, dot(r, f)); dvec3 q = view.pos + r * t - O; return q; }
void Editor::keys() {
    Ui& u = Ui::get(); Input& in = *u.in; if (u.typing() || lib || launch || setts || lab) return; bool ct = in.ctrl(), sh = in.shift(); if (ct && in.pressed[key::Z]) doUndo(sh); else if (ct && in.pressed[key::Y]) doUndo(true); else if (ct && in.pressed[key::S]) { std::string e; if (A.saveCraft(c, &e)) A.toast(T("Cohete guardado", "Rocket saved"), "save", th::ok); } else if (ct && in.pressed[key::O]) lib = true; else if (ct && in.pressed[key::D] && sel) grab(sel, true); if (ct) return;
    if (in.pressed[key::X]) { static const int S[] = {1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 24}; int k = 0; while (k < 10 && S[k] < symN) k++; symN = S[(k + (sh ? 10 : 1)) % 11]; A.sound(Snd::UiTab); } if (in.pressed[key::C]) snapAng = !snapAng; if (in.pressed[key::V]) autoSize = !autoSize; if (in.pressed[key::Del] || in.pressed[key::Back]) { if (holding) { if (!fresh) { holding = false; changed(); } else holding = false; A.sound(Snd::PartDelete); } else if (sel) { if (easy()) easyRemove(sel); else removePart(sel); } } if (in.pressed[key::Home]) fit(); if (in.pressed[key::K] && A.set.build && !c.parts.empty()) cutMode(!cutOn_); if (in.pressed[key::N1]) tab = 0; if (in.pressed[key::N2]) tab = 1; if (in.pressed[key::N3]) tab = 2; if (in.pressed[key::N4]) tab = 3;
    if (holding) { double a = sh ? 15 * DEG : PI / 2; struct K { int k; dvec3 ax; double s; }; for (auto& q : {K{key::W, X0, -1}, K{key::S, X0, 1}, K{key::A, Z0, 1}, K{key::D, Z0, -1}, K{key::Q, Y0, 1}, K{key::E, Y0, -1}}) if (in.pressed[q.k]) { turn = normalize(turn * dquat::axisAngle(q.ax, q.s * a)); A.sound(Snd::PartRotate); } if (in.pressed[key::F]) { turn = normalize(turn * dquat::axisAngle(X0, PI)); A.sound(Snd::PartRotate); } if (in.pressed[key::Space]) turn = dquat(); }
    else { if (in.pressed[key::F] && sel) { int i = c.index(sel); if (i >= 0) { auto& p = c.parts[(size_t)i]; tgtW = p.center(); distW = clampv(maxv(p.D, p.L) * 2.6, .2, 200.); fitT = 1; } } double v = camD * .8 * u.dt; if (in.down[key::W] || in.down[key::Up]) { tgt.z += v; fitT = 0; } if (in.down[key::S] || in.down[key::Down]) { tgt.z -= v; fitT = 0; } if (in.down[key::A] || in.down[key::Left]) yaw -= 1.6 * u.dt; if (in.down[key::D] || in.down[key::Right]) yaw += 1.6 * u.dt; }
}
void Editor::update(double dt) { { Audio::Loop k; k.key = 1; k.kind = L_WORKSHOP; k.level = .45f; k.ui = true; Audio::get().loop(k); }
    Ui& u = Ui::get(); Input& in = *u.in; const Room& Rm = ROOMS[env]; bool modal = lib || launch || setts || lab; keys(); if (dirty && (dirtyT -= dt) <= 0) { dirty = false; st = craftStats(c, EARTH, 0); if (easy()) miss_ = c.parts.empty() ? std::vector<facil::Falta>() : facil::falta(c, st, have()); if (S.on) { costAll = S.cost(c, &costProp); locked = S.missing(c); } }
    dvec3 lo, hi; c.bounds(lo, hi); if (prevOn_) { dvec3 a, b; prev_.bounds(a, b); lo.z = minv(lo.z, a.z + prevO_.z); } double zt = c.parts.empty() ? 0 : -lo.z + (env == 0 ? .015 : env == 1 ? .25 : 1.2); oz += (zt - oz) * (1 - std::exp(-dt * 7)); if (first) { oz = zt; first = false; } O = Rm.base + dvec3(0, 0, oz);
    if (fitT > 0) { double k = 1 - std::exp(-dt * 6); tgt = tgt + (tgtW - tgt) * k; camD += (distW - camD) * k; fitT -= dt * .8; } bool over = !u.wantMouse && !modal && !u.popupOpen();
    if (over || u.in->mdown[3]) { if (in.mdown[3] && length(u.dmouse) > 0) { yaw -= u.dmouse.x * .0052 * A.set.sens; pitch = clampv(pitch + u.dmouse.y * .0045 * A.set.sens * (A.set.invY ? -1 : 1), -1.35, 1.45); } } if (over && in.mdown[2]) { dvec3 r = view.right(), up = cross(r, normalize(view.fwd)); double k = 2 * camD * std::tan(view.fov / 2) / u.H; tgt = tgt - r * (u.dmouse.x * k) + up * (u.dmouse.y * k); fitT = 0; }
    if (over && in.wheel != 0) { if (holding && in.shift()) heldK = clampv(heldK * std::pow(1.08, in.wheel), .1, 12.); else { camD = clampv(camD * std::pow(.88, in.wheel), .12, length(Rm.hi - Rm.lo) * 1.6); distW = camD; fitT = 0; } } if (in.hasPad) { yaw -= in.axis[pad::RX] * 1.8 * dt; pitch = clampv(pitch + in.axis[pad::RY] * 1.4 * dt, -1.35, 1.45); }
    // camara dentro del edificio
    view = viewAt(O + tgt, camD); cutStep(dt);
    dvec3 rd = ray(u.mouse); if (modal) { hov = 0; press = false; return; }
    if (!holding) {
        int il = -1; double t; dvec3 lp; int i = over ? pick(view.pos, rd, t, lp, &il) : -1; hov = i < 0 ? 0 : il >= 0 ? loose[(size_t)il].parts[(size_t)i].uid : c.parts[(size_t)i].uid;
        if (cutOn_) { hov = 0; press = false; return; }
        if (painting) { if (over && hov && in.mdown[1] && il < 0) { bool alt = in.down[key::LAlt]; if (alt) { brush = c.parts[(size_t)i].paint; painting = true; } else if (hov != pick3) { push(hashStr("pincel") & 0xffffffff); pick3 = hov; each(hov, [&](CraftPart& p) { p.paint = brush; }); A.sound(Snd::Paint); } } if (!in.mdown[1]) pick3 = 0; return; }
        if (over && in.mpressed[1]) { press = true; pressAt = u.mouse; pressUid = hov; if (hov && in.down[key::LAlt]) { grab(hov, true); press = false; } } if (press && in.mdown[1] && pressUid && length(u.mouse - pressAt) > (easy() ? 14 : 7)) { press = false; grab(pressUid, false); } if (press && in.mreleased[1]) { press = false; sel = pressUid; if (sel) { A.sound(Snd::UiClick); if (tab == 0 || tab == 3) tab = 1; } }
    } else {
        hold += dt; if (length(u.mouse - pressAt) > 18) moved = true; snap = over ? findSnap(view.pos, rd, u.mouse) : Snap(); if (in.mpressed[3] && !in.mdown[1] && false) cancel();
        if (dragging) { if (in.mreleased[1] || !in.mdown[1]) { if (!moved && fresh) dragging = false; else if (over) drop(); else if (u.mouse.x < 420) { bool f = fresh; holding = false; if (!f) { changed(); } A.sound(Snd::PartDelete); } else if (fresh) dragging = false; else cancel(); } }
        else if (in.mpressed[1]) { if (over) drop(); else if (u.mouse.x < 420 && hold > .15) { bool f = fresh; holding = false; if (!f) changed(); } }
    }
}
void Editor::frame(FrameDesc& f) {
    Renderer& R = Renderer::get(); const Room& Rm = ROOMS[env]; f.view = view; f.body = EARTH; f.interior = true; f.terrain = f.stars = f.bodies = false; f.time = A.clock; f.shadowR = maxv(1.2, camD * 1.3); f.useShadowCenter = true; f.shadowCenter = O + tgt; f.keyDir = env == 0 ? dvec3(.35, -.82, .46) : env == 1 ? dvec3(.18, -.85, .5) : dvec3(.35, -.75, .55); f.keyLux = env == 2 ? 3.f : 5.f; f.keyColor = {1, .93f, .82f}; f.ambient = 1; f.expBias = .15f;
    if (const Mesh* m = MeshLib::get().find(Rm.mesh)) { MeshDraw d; d.mesh = m->id; d.key = 77 + (u64)env; d.skin.wear = .5f; d.diam = 1; R.add(d); int n = 0; for (auto& s : m->sockets) if (s.name.rfind("luz", 0) == 0) n++; for (auto& s : m->sockets) if (s.name.rfind("luz", 0) == 0) { LightDef l; l.pos = dvec3(s.pos); double H = Rm.hi.z - Rm.lo.z; l.radius = (float)(H * 2.6); l.color = Rm.lamp * (float)(Rm.cd * 4 / maxv(4, n) * (s.size < .3 && env == 0 ? .3 : 1)); R.add(l); } }
    else { LightDef l; l.pos = Rm.base + dvec3(2, -3, 6); l.radius = 60; l.color = vec3(1, .95f, .9f) * 30.f; R.add(l); }
    if (probe) { R.captureProbe(f, Rm.base + dvec3(env == 0 ? 0 : 3, env == 0 ? -1 : -4, env == 0 ? .6 : env == 1 ? 3 : 12)); probe = false; }
    pumpDesigns(); ds.clear(); int selS = 0, hovS = 0; for (auto& p : c.parts) { if (p.uid == sel && p.sym) selS = p.sym; if (p.uid == hov && p.sym) hovS = p.sym; } auto put = [&](const CraftPart& p, u8 mk, u64 k) { Pose s; s.mark = mk; s.water = p.def->type == PT::Bottle ? (float)p.cfg.water : -1; s.dep = p.def->type == PT::Leg && xray ? 1.f : 0.f; drawPart(ds, refOf(p, O, {}), s, k + ((u64)p.uid << 11), A.clock); };
    if (prevOn_ && easy() && !holding) { for (auto& q : prev_.parts) { if (hidden(q)) continue; CraftPart p = q; p.pos = p.pos + prevO_; put(p, c.index(p.uid) < 0 ? 1 : 0, 3ull << 40); } for (auto& l : loose) for (auto& p : l.parts) put(p, 4, 2ull << 40); for (auto& d : ds) R.add(d); return; }
    if (cutOn_ || !cutD_.empty()) { std::set<int> va; if (cutOn_ && cutH_ >= 0 && cutV_ == ver_) for (auto& x : cuts_[(size_t)cutH_].cae) va.insert(x.first); for (auto& p : c.parts) { if (hidden(p)) continue; const u8 mk = va.count(p.uid) ? 2 : 0; const auto it = cutD_.find(p.uid); if (it == cutD_.end()) put(p, mk, 1ull << 40); else { CraftPart q = p; q.pos = q.pos + it->second; put(q, mk, 1ull << 40); } } }
    else for (auto& p : c.parts) { if (hidden(p)) continue; u8 mk = p.uid == sel ? 2 : p.uid == hov ? 1 : selS && p.sym == selS ? 2 : hovS && p.sym == hovS && !holding ? 1 : 0; if (holding && mk == 1) mk = 0; put(p, mk, 1ull << 40); } for (auto& l : loose) for (auto& p : l.parts) put(p, p.uid == hov ? 1 : 4, 2ull << 40);
    if (holding) { Craft h = sized(snap); if (snap.ok && (snap.target >= 0 || c.parts.empty())) { Craft t = c; std::vector<int> ad; merge(t, h, snap, &ad); t.layout(); for (int i : ad) put(t.parts[(size_t)i], 1, 3ull << 40); } else if (Ui::get().mouse.x > 420 || moved) { h.parts[0].at.off = tgtDrop(); h.parts[0].at.turn = turn; h.layout(); for (auto& p : h.parts) put(p, 4, 3ull << 40); } }
    for (auto& d : ds) R.add(d);
}
std::string Editor::info() {
    std::string s = strf("taller: cortes %zu (faltan %d, %s), armado %d, faltan %zu, %zu piezas, %zu sueltas, en la mano %d, elegida %s, simetria %d, deshacer %zu, rehacer %zu, masa %.2f, dv %.0f |", cuts().size(), cutLack_, cutOn_ ? "cortando" : "no", A.set.build, miss_.size(), c.parts.size(), loose.size(), holding ? (int)held.parts.size() : 0, c.index(sel) >= 0 ? c.parts[(size_t)c.index(sel)].def->id.c_str() : "-", symN, undo_.size(), redo_.size(), st.mass, st.plan.dv());
    std::map<std::string, int> n; for (auto& p : c.parts) n[p.def->id]++; for (auto& k : n) s += strf(" %s x%d", k.first.c_str(), k.second); return s;
}
std::unique_ptr<Scene> makeEditor() { return std::make_unique<Editor>(); }

} // namespace ig

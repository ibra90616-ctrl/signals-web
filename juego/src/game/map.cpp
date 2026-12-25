// Ignis — mapa: camara y transiciones, que astro se dibuja con su relieve, calculo del trayecto en otro hilo, maniobras y viajes.
#include "game/map_impl.h"

namespace ig {
using namespace mapa;
static const dvec3 Z0(0, 0, 1); static const double FOV = 45 * DEG, DAY = 86400;
static double s5(double x) { x = clampv(x, 0., 1.); return x * x * x * (x * (x * 6 - 15) + 10); }

const char* deB(BodyId b) { static const char* N[][2] = {{"del Sol", "of the Sun"}, {"de la Tierra", "of Earth"}, {"de la Luna", "of the Moon"}, {"de Marte", "of Mars"}, {"de Mercurio", "of Mercury"}, {"de Venus", "of Venus"}}; return b >= 0 && b < BODY_COUNT ? N[(int)b][gLang ? 1 : 0] : "?"; }
const char* aB(BodyId b) { static const char* N[][2] = {{"al Sol", "to the Sun"}, {"a la Tierra", "to Earth"}, {"a la Luna", "to the Moon"}, {"a Marte", "to Mars"}, {"a Mercurio", "to Mercury"}, {"a Venus", "to Venus"}}; return b >= 0 && b < BODY_COUNT ? N[(int)b][gLang ? 1 : 0] : "?"; }
const char* laB(BodyId b) { static const char* N[][2] = {{"el Sol", "the Sun"}, {"la Tierra", "Earth"}, {"la Luna", "the Moon"}, {"Marte", "Mars"}, {"Mercurio", "Mercury"}, {"Venus", "Venus"}}; return b >= 0 && b < BODY_COUNT ? N[(int)b][gLang ? 1 : 0] : "?"; }
std::string place(double lat, double lon) { return strf("%.2f° %s   %.2f° %s", std::fabs(lat) / DEG, lat >= 0 ? "N" : "S", std::fabs(lon) / DEG, lon >= 0 ? "E" : T("O", "W")); }

// ---------- Camara ----------
dvec3 MapView::Impl::focusPos() const { if (look.ship) if (Vessel* v = W.find(look.ship)) return bodyPos(v->body, W.t) + v->r; return bodyPos(look.b, W.t); }
double MapView::Impl::base(const Look& l) const { return l.ship ? 0 : body(l.b).radius * .97; }   // al acercarse a un astro la rueda manda sobre la altura, no sobre la distancia al centro
void MapView::Impl::range(const Look& l, double& lo, double& hi) const { const Body& B = body(l.b); lo = std::log(l.ship ? 4e4 : l.b == SUN ? 4e9 : B.radius * .03 + (B.atmTop > 0 ? 180e3 : 60e3)); hi = std::log(9e11); }
void MapView::Impl::center(const Look& l, double dist) {
    dvec3 old = foc; BodyId was = about; bool sun = !look.ship && look.b == SUN; look = l; Vessel* v = l.ship ? W.find(l.ship) : nullptr; if (l.ship && !v) look = {0, about}; about = v ? v->body : look.b; const double R = body(about).radius; dvec3 c = focusPos();
    if (dist <= 0) { if (v) { double r = about == SUN ? 6e10 : fit(length(v->r)); dist = about == was && !sun && D < r * 1.4 ? D : r; } else if (about == SUN) dist = sun ? D : 5e11; else dist = about == was && !sun ? clampv(D, 1.5 * R, 14 * R) : 4.3 * R; }
    double lo, hi; range(look, lo, hi); lg = lz = clampv(std::log(maxv(1., dist - base(look))), lo, hi); off = old - c; s = opened ? 0 : 1; d0 = D; double d1 = base(look) + std::exp(lg); bump = maxv(0., std::log(maxv(1., length(off) * .8)) - std::log(maxv(d0, d1))); sd = .6 + minv(1., bump * .13); menuOn = false;
    turn = false; if (opened && about != was && !v) { turn = true; if (about == SUN) { yawT = yaw; pitchT = maxv(pitch, .66); } else { dvec3 S = normalize(at(about) * -1.), m = S * .95 - cam.z; if (length(m) < .3) m = anyPerp(S) + S * .6; face(about, m, yawT, pitchT); } }   // al ir a otro astro la vista gira sola hacia el lado iluminado
}
void MapView::Impl::face(BodyId b, const dvec3& m, double& y, double& p) const { dvec3 P = bodyRot(b, W.t) * Z0, X(1, 0, 0), a = normalize(X - P * dot(P, X)), c = cross(P, a); y = std::atan2(dot(m, c), dot(m, a)); p = clampv(std::asin(clampv(dot(normalize(m), P), -1., 1.)), -.2, .7) * .6 + .28; }
void MapView::Impl::cycle(int d) {
    std::vector<Look> v; if (W.active()) v.push_back({W.focus, W.active()->body}); static const BodyId O[] = {SUN, MERCURY, VENUS, EARTH, MOON, MARS}; BodyId home = W.active() ? W.active()->body : EARTH; v.push_back({0, home}); if (body(home).parent != NO_BODY && home != SUN) v.push_back({0, body(home).parent}); for (BodyId b : O) { Look l{0, b}; if (std::find(v.begin(), v.end(), l) == v.end()) v.push_back(l); }
    int i = 0; for (size_t k = 0; k < v.size(); k++) if (v[k] == look) i = (int)k; int n = (int)v.size(); center(v[(size_t)((i + d + n) % n)]); A.sound(Snd::UiTab, .5f);
}
void MapView::Impl::camera(double dt) {
    Ui& u = Ui::get(); if (look.ship && !W.find(look.ship)) center({0, about}); Vessel* v = look.ship ? W.find(look.ship) : nullptr; about = v ? v->body : look.b; const double R = body(about).radius; double lo, hi; range(look, lo, hi); lg = clampv(lg, lo, hi); lz += (lg - lz) * (1 - std::exp(-dt * 13)); double D1 = base(look) + std::exp(lz); dvec3 c = focusPos(); if (s < 1) s = minv(1., s + dt / sd);
    if (s < 1) { double h = s5(s / .36) * (1 - s5((s - .64) / .36)); foc = c + off * (1 - s5((s - .2) / .6)); D = std::exp(mixd(std::log(d0), std::log(D1), s5(s)) + bump * h); } else { foc = c; D = D1; }
    double k = about == SUN ? 1 : smoothstep(std::log(9 * R), std::log(70 * R), std::log(D)); dvec3 U = normalize((about == SUN ? Z0 : bodyRot(about, W.t) * Z0) * (1 - k) + Z0 * k); up = cut ? U : normalize(up + (U - up) * (1 - std::exp(-dt * 5)));
    if (std::isfinite(lastT) && about != SUN) { double co = v ? (landed(*v) ? 1. : 0.) : 1 - smoothstep(1.2, 2., D / R); yaw += body(about).spin() * (W.t - lastT) * co; } lastT = W.t; if (turn) { double e = 1 - std::exp(-dt * 3.2), dy = std::remainder(yawT - yaw, TAU); yaw += dy * e; pitch += (pitchT - pitch) * e; if (std::fabs(dy) + std::fabs(pitchT - pitch) < .004) turn = false; } yaw = std::remainder(yaw, TAU); pitch = clampv(pitch, -89.3 * DEG, 89.3 * DEG);   // cerca del suelo, o mirando una nave posada, la camara gira con el astro
    dvec3 X(1, 0, 0), a = normalize(X - up * dot(up, X)), b = cross(up, a), h = a * std::cos(yaw) + b * std::sin(yaw); cam.pos = foc + (h * std::cos(pitch) + up * std::sin(pitch)) * D; dvec3 cb = bodyPos(about, W.t), q = cam.pos - cb; double r = length(q), mn = about == SUN ? R * 2 : R + 45e3; if (r < mn) cam.pos = cb + (r > 1 ? q / r : up) * mn;
    cam.z = normalize(foc - cam.pos); dvec3 x = cross(cam.z, up); cam.x = length(x) > 1e-6 ? normalize(x) : cross(up, h); cam.y = cross(cam.x, cam.z); cam.F = u.H / 2 / std::tan(FOV / 2); cam.cx = u.W / 2; cam.cy = u.H / 2; cam.zn = maxv(1., D * 1e-4);
}
void MapView::Impl::ensure(BodyId b) { if (b == SUN || b == NO_BODY || loading || Terrain::get().ready(b)) return; loading = true; loadB = b; auto f = loadOk = std::make_shared<std::atomic<bool>>(false); Jobs::get().push([b, f] { Terrain::get().load(b); *f = true; }); }
void MapView::Impl::join() { while (loading && !*loadOk) std::this_thread::sleep_for(std::chrono::milliseconds(2)); loading = false; }
MapView::Impl::~Impl() { if (trip) trip->stop = true; join(); tex.destroy(); for (auto& d : disc) d.destroy(); }

void MapView::Impl::update(double dt) {
    Input& in = A.in; Ui& u = Ui::get(); Vessel* v = W.active(); vec2 dm = u.mouse - lastM; lastM = u.mouse; const bool fr = !u.wantMouse;
    if (in.pressed[key::Tab]) cycle(in.shift() ? -1 : 1); if (fr && in.wheel != 0 && !hotH && !grab) { lg -= in.wheel * .19; in.wheel = 0; } if ((in.mpressed[3] || in.mpressed[2]) && fr) { rot = true; menuOn = false; dm = vec2(0, 0); } if (!in.mdown[3] && !in.mdown[2]) rot = false;
    const double R = body(about).radius, k = look.ship || about == SUN ? .0045 : clampv((D - R) / R / cam.F * 1.15, 2e-5, .0045); if (rot || (press && moved && in.mdown[1] && !grab)) { yaw -= dm.x * k; pitch += dm.y * k; turn = false; } double ka = dt * 1.6 * k / .0045; yaw += ka * (in.down[key::Right] - in.down[key::Left]); pitch += ka * (in.down[key::Up] - in.down[key::Down]); if (in.down[key::PgUp]) lg -= dt * 2.2; if (in.down[key::PgDn]) lg += dt * 2.2;
    camera(dt); if (loading) { if (*loadOk) loading = false; else if (v && length(at(loadB) - at(v->body) - v->r) < 6 * body(loadB).soi) join(); }   // si la nave esta por llegar a ese astro el vuelo tambien lo va a cargar: se espera
    if (sel >= (int)ap.nodes.size()) sel = (int)ap.nodes.size() - 1; recalc(false); tripPoll();
}
void MapView::Impl::frame(FrameDesc& f) {
    Renderer& R = Renderer::get(); BodyId b = SUN; double best = 0; for (int i = 1; i < BODY_COUNT; i++) { double p = px((BodyId)i) * (i == shown ? 1.25 : 1.); if (p > best) { best = p; b = (BodyId)i; } } if (best < 6) b = SUN; if (b != SUN && !Terrain::get().ready(b)) { ensure(b); b = SUN; }   // con relieve va un solo astro, el que se ve mas grande; el resto son esferas del cielo
    if (b != shown || cut) { R.resetHistory(); f.cut = true; } shown = b; cut = false; dquat q = bodyRot(b, W.t); f.view.pos = rotInv(q, cam.pos - at(b)); f.view.fwd = rotInv(q, cam.z); f.view.up = rotInv(q, cam.y); f.view.fov = FOV; double alt = b == SUN ? 1e9 : length(f.view.pos) - body(b).radius; f.view.zn = maxv(.5, alt * .02); f.wet = 0; f.shadowR = 1e7; f.terrain = b != SUN; if (alt > 1.9e6) f.clouds = 0; skyFrame(f, R, b, W.t); f.terrain = b != SUN; { double k = b == SUN ? 1 : length2(at(b)) / sqr(1.496e11) * (body(b).atmTop > 0 ? 1 : 1.5); f.expMin = (float)(.016 * k); f.expMax = (float)(.03 * k); }
}

// ---------- Trayecto ----------
Aim MapView::Impl::aimNow() const { Aim a; if (nav.ship) { if (Vessel* o = W.find(nav.ship)) { a.k = 2; a.ship = o->id; a.c = o->body; a.t = W.t; a.r = o->r; a.v = o->v; if (landed(*o)) a.k = 0; } } else if (nav.body >= 0 && nav.body < BODY_COUNT && nav.body != SUN) { a.k = 1; a.b = (BodyId)nav.body; a.c = body(a.b).parent; a.t = W.t; } return a; }
static bool refState(const Aim& a, double t, dvec3& r, dvec3& v) { if (a.k == 1) { bodyRel(a.b, t, r, v); return true; } return a.k == 2 && kepler(body(a.c).mu, a.r, a.v, t - a.t, r, v); }
static void solve(Calc& o) {
    o.c = course(o.b, o.t, o.r, o.v, o.mv, 10, 1100 * DAY); auto& L = o.c.legs; o.mk.clear(); int firstPl = -1, lastNode = -1; for (size_t i = 0; i < L.size(); i++) lastNode = maxv(lastNode, L[i].node); for (size_t i = 0; i < L.size(); i++) if (L[i].node == lastNode && firstPl < 0) firstPl = (int)i;
    for (size_t i = 0; i < L.size(); i++) {
        const LegX& g = L[i]; const Conic& c = g.c; if (!c.ok) continue; const double R = body(c.b).radius; auto add = [&](Mk k, double t, double nu) -> MarkX& { MarkX m; m.k = k; m.leg = (int)i; m.t = t; m.nu = nu; m.p = c.at(nu); m.alt = c.rad(nu) - R; m.v = length(c.vel(nu)); m.plan = g.node >= 0; o.mk.push_back(m); return o.mk.back(); };
        if (!g.dup && (c.e >= 1 || c.ra - c.rp > 400)) { double t = c.e < 1 ? c.pass(PI, c.t0) : NAN; if (std::isfinite(t)) add(Mk::Ap, t, PI); t = c.pass(0, c.t0); if (std::isfinite(t) && c.rp > R) add(Mk::Pe, t, 0); }
        if (!g.dup && std::isfinite(g.l.tAir)) add(Mk::Air, g.l.tAir, c.nuAt(g.l.tAir)); if (g.l.end == LegEnd::Impact) { double t = g.l.t1; dvec3 p; impact(c, t, false, t, p); add(Mk::Hit, t, c.nuAt(t)).dir = normalize(p); } else if (g.l.end == LegEnd::Encounter) add(Mk::Enter, g.l.t1, c.n1).to = g.l.next; else if (g.l.end == LegEnd::Escape) add(Mk::Leave, g.l.t1, c.n1).to = g.l.next;
        if (o.aim.k && o.aim.c == c.b && (i == 0 || (int)i == firstPl)) { // relacion con la orbita del objetivo
            dvec3 r, v; double an, dn, ang; if (refState(o.aim, c.t0, r, v) && planeNodes(c, cross(r, v), an, dn, ang) && ang > 4e-4) { double t = c.pass(an, c.t0); if (std::isfinite(t)) add(Mk::An, t, an).x = ang; t = c.pass(dn, c.t0); if (std::isfinite(t)) add(Mk::Dn, t, dn).x = ang; } }
    }
    if (o.aim.k) { // maxima cercania, en lo que queda del viaje despues de la ultima maniobra
        MarkX b; b.x = INFINITY; for (size_t i = (size_t)maxv(0, firstPl); i < L.size(); i++) { const LegX& g = L[i]; const Conic& c = g.c; if (!c.ok || c.b != o.aim.c) continue; if (g.l.end == LegEnd::Encounter && g.l.next == o.aim.b) { b.x = INFINITY; break; } dvec3 r, v; if (!refState(o.aim, c.t0, r, v)) continue; if (o.aim.k == 1 && c.ra < .5 * length(r)) continue; double t1 = c.closed ? c.t0 + c.T * 14 : c.t1; int n = clampv((int)((t1 - c.t0) / (c.e < 1 ? c.T : INFINITY) * 44), 60, 640);
            Near q = closest([&](double t, dvec3& a, dvec3& w) { c.state(t, a, w); }, [&](double t, dvec3& a, dvec3& w) { refState(o.aim, t, a, w); }, c.t0, t1, n, 1.25, 2e3); if (q.d < b.x) { b.k = Mk::Near; b.leg = (int)i; b.t = q.t; b.nu = c.nuAt(q.t); b.x = q.d; b.v = q.v; b.p = q.a; b.q = q.b; b.alt = length(q.a) - body(c.b).radius; b.plan = g.node >= 0; } } if (std::isfinite(b.x)) o.mk.push_back(b); }
    o.path.clear(); if (o.track && !L.empty() && L[0].c.ok) { const Conic& c = L[0].c; double t1 = c.e < 1 ? c.t0 + 1.6 * c.T : minv(c.t1, c.t0 + 4 * 3600); if (L[0].l.end == LegEnd::Impact) t1 = minv(t1, L[0].l.t1); for (int i = 0; i <= 320; i++) { double t = c.t0 + (t1 - c.t0) * i / 320; o.path.push_back(normalize(rotInv(bodyRot(c.b, t), c.at(c.nuAt(t))))); } }
}
void MapView::Impl::accept(std::shared_ptr<Calc> c) { // el choque se afina aca con el relieve: en el otro hilo no se puede, porque el vuelo cambia el suelo de los sitios
    C = c; for (auto& m : C->mk) if (m.k == Mk::Hit) { const LegX& g = C->c.legs[(size_t)m.leg]; dvec3 p; double t; if (impact(g.c, g.l.t1, true, t, p)) { m.t = t; m.dir = normalize(p); m.nu = g.c.nuAt(t); m.p = g.c.at(m.nu); m.v = length(g.c.vel(m.nu) - cross(bodyOmega(g.c.b, t), m.p)); } }
}
void MapView::Impl::recalc(bool sync) {
    Vessel* v = W.active(); if (!v || landed(*v)) { C = nullptr; last = nullptr; std::lock_guard<std::mutex> g(sh->m); sh->out = nullptr; return; } std::shared_ptr<Calc> r; { std::lock_guard<std::mutex> g(sh->m); r = std::move(sh->out); sh->out = nullptr; } if (r && r->ship == v->id && r->b == v->body) accept(r);
    if (C && (C->ship != v->id || C->b != v->body)) { C = nullptr; sync = true; } Aim a = aimNow(); double now = nowSeconds(); bool ch = !last || last->track != track || !last->aim.same(a) || last->mv.size() != ap.nodes.size(); if (!ch) for (size_t i = 0; i < ap.nodes.size(); i++) if (ap.nodes[i].t != last->mv[i].t || length2(ap.nodes[i].dv - last->mv[i].dv) > 0) ch = true;
    bool push = v->curThrust > 0 || v->fl.rho > 1e-9 || v->fl.agl < 3e3; if (!sync && (sh->busy || !(ch || now - tLast > (push ? .08 : .4)))) return; if (sync && !ch && C && !push && now - tLast < .4) return;
    auto k = std::make_shared<Calc>(); k->ship = v->id; k->b = v->body; k->t = W.t; k->r = v->r; k->v = v->v; k->mv = ap.nodes; k->aim = a; k->track = track; last = std::make_shared<Calc>(*k); tLast = now;
    if (sync) { solve(*k); accept(k); return; } sh->busy = true; auto S = sh; Jobs::get().push([S, k] { solve(*k); { std::lock_guard<std::mutex> g(S->m); S->out = k; } S->busy = false; }, true);
}
double MapView::Impl::when(const MarkX& m) const { const LegX* g = leg(m.leg); if (g && g->c.closed && m.k != Mk::Near && m.k != Mk::Air) { double t = g->c.pass(m.nu, maxv(W.t, g->l.t0)); if (std::isfinite(t)) return t; } return m.t; }
// Donde se dibuja el astro de un tramo: donde esta ahora si la nave ya anda por ahi (o si es el centro de la vista), y si no, donde va a estar cuando la nave llegue.
dvec3 MapView::Impl::anchor(int i) const {
    auto& L = C->c.legs; BodyId b = L[(size_t)i].c.b; if (b == SUN) return dvec3(0); if (b == C->b || b == body(C->b).parent || (!look.ship && look.b == b)) return at(b); int j = i; while (j > 0 && L[(size_t)j - 1].c.b == b) j--; dvec3 r, v; bodyRel(b, L[(size_t)j].l.t0, r, v); BodyId p = body(b).parent; return p == SUN ? r : (j > 0 && L[(size_t)j - 1].c.b == p ? anchor(j - 1) : at(p)) + r;
}

// ---------- Maniobras ----------
bool MapView::Impl::canEdit() const { return flying() && ap.mode == AP::Off && !nav.trip(W.focus); }
int MapView::Impl::addNode(double t, const dvec3& dv) {
    if (!canEdit()) { A.toast(nav.trip(W.focus) ? T("El piloto de viaje está a cargo. Detenelo para cambiar las maniobras", "The trip pilot is in charge. Stop it to change maneuvers") : ap.mode != AP::Off ? T("El piloto automático está trabajando. Detenelo para cambiar las maniobras", "The autopilot is working. Stop it to change maneuvers") : T("Primero hay que estar volando", "You need to be flying first"), "info", th::warn); A.sound(Snd::UiError, .5f); return -1; } if (ap.nodes.size() >= 9 || !std::isfinite(t + length2(dv))) { A.sound(Snd::UiError, .5f); return -1; }
    Maneuver m; m.t = maxv(t, W.t + 5); m.dv = dv; size_t i = 0; while (i < ap.nodes.size() && ap.nodes[i].t <= m.t) i++; ap.nodes.insert(ap.nodes.begin() + (long)i, m); sel = (int)i; menuOn = false; A.sound(Snd::PartSnap, .45f); return sel;
}
void MapView::Impl::delNode(int i) { if (i < 0 || i >= (int)ap.nodes.size() || ap.mode != AP::Off) return; ap.nodes.erase(ap.nodes.begin() + i); sel = minv(sel, (int)ap.nodes.size() - 1); grab = 0; A.sound(Snd::PartDrop, .4f); }
void MapView::Impl::setTime(int i, double t) { double lo = i > 0 ? ap.nodes[(size_t)i - 1].t + 5 : W.t + 5, hi = i + 1 < (int)ap.nodes.size() ? ap.nodes[(size_t)i + 1].t - 5 : 1e18; if (std::isfinite(t)) ap.nodes[(size_t)i].t = maxv(lo, minv(t, hi)); }
bool MapView::Impl::chain(BodyId& b, double& t, dvec3& r, dvec3& v) const { // estado de partida para una maniobra nueva: despues de la ultima que ya hay, o ahora
    Vessel* s = W.active(); if (!s || landed(*s)) return false; b = s->body; t = W.t; r = s->r; v = s->v; if (C && C->mv.size() == ap.nodes.size()) for (size_t i = C->c.nodes.size(); i-- > 0;) if (C->c.nodes[i].ok) { auto& n = C->c.nodes[i]; b = n.b; t = n.t; r = n.r; v = n.w; break; } return true;
}
void MapView::Impl::exec() {
    Vessel* v = W.active(); if (!v || ap.nodes.empty() || ap.mode != AP::Off) return; if (!v->controllable()) { A.toast(T("La nave no tiene control a bordo", "The ship has no onboard control"), "triangle-alert", th::warn); A.sound(Snd::UiError, .5f); return; } ApParams p; ap.start(AP::Node, p, W, *v); A.toast(T("El piloto automático se encarga de la maniobra", "The autopilot will take care of the maneuver"), "navigation", th::ok);
}
void MapView::Impl::warpTo(double t) { if (std::isfinite(t) && t > W.t + 2) { nav.warpTo = t; W.paused = false; } }
void MapView::Impl::quick(int k) {
    recalc(true); BodyId b; double t; dvec3 r, v, a, w; if (!canEdit() || !chain(b, t, r, v)) { A.sound(Snd::UiError, .5f); return; } double lead = ap.nodes.empty() ? 20 : 1; kepler(body(b).mu, r, v, lead, a, w); t += lead; Maneuver m;
    if (k == 5) { std::vector<Maneuver> g; if (ap.nodes.size() > 7 || !planGeo(b, t, a, w, g) || g.size() < 2) { A.toast(T("Hace falta una órbita baja, cerrada y casi redonda", "It takes a low, closed and nearly round orbit"), "info", th::warn, 5); A.sound(Snd::UiError, .5f); return; } int s = addNode(g[0].t, g[0].dv); if (s >= 0) { addNode(g[1].t, g[1].dv); sel = s; } return; }
    if (k < 2) m = planCircularize(b, t, a, w, k == 0); else if (k == 2) { Aim g = aimNow(); dvec3 x, y; if (!g.k || g.c != b || !refState(g, t, x, y)) return; m = planMatchPlane(b, t, a, w, cross(x, y)); } else m = planChangeAlt(b, t, a, w, k == 4, qAlt); if (!std::isfinite(m.t + length2(m.dv))) { A.sound(Snd::UiError, .5f); return; } if (length(m.dv) < .02) { A.toast(T("No hace falta: ya está así", "Not needed: it's already like that"), "circle-check", th::ok); return; } addNode(m.t, m.dv);
}

// ---------- Viajes ----------
void MapView::Impl::planTrip(BodyId to) {
    if (trip) trip->stop = true; recalc(true); auto T_ = std::make_shared<Trip>(); TripReq& q = T_->q; q.to = to; q.t = W.t; q.b = W.active() ? W.active()->body : EARTH; chainTrip = false; BodyId b; double t; dvec3 r, v;
    if (chain(b, t, r, v)) { Vessel* s = W.active(); q.r = s->r; q.v = s->v; q.orbit = true; Elements e = elements(body(b).mu, r, v); if (!ap.nodes.empty() && e.e < 1 && e.ra < body(b).soi && e.rp > body(b).radius) { chainTrip = true; q.b = b; q.t = t + 1; kepler(body(b).mu, r, v, 1, q.r, q.v); } } if (to == q.b) to = q.to = NO_BODY;   // con maniobras previas que dejan una orbita cerrada, el viaje sale desde ahi
    nav.clear(); nav.body = to; trip = T_; tripOpen = true; menuOn = false; ti = tj = -1; texOk = false; if (to == NO_BODY) return; tAlt = to == EARTH ? entryAlt(EARTH) : parkAlt(to); Jobs::get().push([T_] { T_->ok = tripMap(T_->q, T_->map, &T_->prog, &T_->stop); T_->done = true; }, true);
}
void MapView::Impl::pickBest(bool soon) { if (!trip || !trip->done || !trip->ok) return; const TripMap& m = trip->map; double b = 1e30, k = soon ? (m.kind == TripKind::Moon || m.kind == TripKind::Home ? 60. : 9.) : 0; for (int i = 0; i < m.n; i++) for (int j = 0; j < m.m; j++) { double c = m.cost(i, j, brake); if (!std::isfinite(c)) continue; c += k * (m.date(i) - W.t + m.tof(j) * .3) / DAY; if (c < b && m.date(i) > W.t + 60) { b = c; ti = i; tj = j; } } }
void MapView::Impl::tripMake(bool snap, bool solo) {
    if (!trip || !trip->ok || ti < 0 || trip->planBusy) return; if (!canEdit()) { addNode(NAN); return; } auto T_ = trip; if (!chainTrip) { Vessel* s = W.active(); if (s->body != T_->q.b) { planTrip(T_->q.to); return; } T_->q.t = W.t; T_->q.r = s->r; T_->q.v = s->v; } T_->planBusy = true; T_->solo = solo; const int gi = ti, gj = tj; const double al = tAlt; const bool br = brake;
    Jobs::get().push([T_, gi, gj, al, br, snap] { auto& q = T_->q; T_->planOk = tripNear(q, T_->map, gi, gj, al, snap, br, T_->plan); if (!T_->planOk) { double ta = NAN; Maneuver m; if (planTransfer(q.b, q.t, q.r, q.v, q.to, m, &ta)) { T_->plan = TripPlan(); T_->plan.mv = m; T_->plan.tArr = ta; T_->planOk = true; } } T_->planDone = true; }, true);
}
void MapView::Impl::tripPoll() {
    if (trip && trip->done && !texOk) { texOk = true; if (trip->ok) { pickBest(false); tripTex(); } }
    if (trip && trip->planDone) { trip->planDone = false; trip->planBusy = false; const TripPlan& p = trip->plan; if (!trip->planOk || p.mv.t < W.t + 5) { A.toast(T("No encontré una salida buena en esa fecha. Probá otro punto del gráfico", "Couldn't find a good departure at that date. Try another point on the chart"), "triangle-alert", th::warn, 6); A.sound(Snd::UiError, .5f); }
        else if (canEdit()) { if (!chainTrip) ap.nodes.clear(); if (addNode(p.mv.t, p.mv.dv) >= 0) { if (trip->solo) { nav.voy.leave(W, *W.active(), ap, nav.warpTo, trip->q.to, p, tAlt, brake); W.paused = false; } recalc(true); BodyId b = trip->q.b, c = trip->q.to; tripOpen = false; if (body(b).parent == SUN && b != SUN && c != MOON) center({0, SUN}, fit(maxv(length(at(b)), length(at(c))))); else center({0, b == SUN ? SUN : EARTH}, b == SUN ? 0 : fit(4e8)); A.toast(strf(T("Salida planeada: %s, dentro de %s", "Departure planned: %s, in %s"), speed(length(p.mv.dv)).c_str(), timeStr(p.mv.t - W.t).c_str()), "rocket", th::ok, 6); } } }
    if (meetJob && meetJob->done) { auto J = std::move(meetJob); meetJob = nullptr; if (J->ok && canEdit() && J->m.mv.front().t > W.t + 2) { for (auto& m : J->m.mv) addNode(m.t, m.dv); sel = maxv(0, (int)ap.nodes.size() - (int)J->m.mv.size()); A.toast(strf(T("Encuentro planeado: %s, dentro de %s", "Rendezvous planned: %s, in %s"), speed(J->m.dv).c_str(), timeStr(J->m.tMeet - W.t).c_str()), "satellite", th::ok, 6); } else { A.toast(T("No encontré un camino bueno hasta esa nave", "Couldn't find a good path to that ship"), "triangle-alert", th::warn, 5); A.sound(Snd::UiError, .5f); } }
}
void MapView::Impl::planMeet() {
    recalc(true); Vessel *v = W.active(), *o = nav.ship ? W.find(nav.ship) : nullptr; BodyId b; double t; dvec3 r, u, a, w; if (!v || !o || o == v || meetJob) return; if (!canEdit()) { addNode(NAN); return; } if (landed(*o) || !chain(b, t, r, u) || o->body != b) { A.toast(T("Las dos naves tienen que estar en órbita del mismo astro", "Both ships must be orbiting the same body"), "info", th::warn, 5); A.sound(Snd::UiError, .5f); return; }
    kepler(body(b).mu, o->r, o->v, t - W.t, a, w); auto J = meetJob = std::make_shared<Meeting>(); bool h = hurry; Jobs::get().push([=] { std::vector<Maneuver> m; if (!h && planRendezvous(b, t, r, u, a, w, m) && !m.empty()) { J->m.mv = m; J->m.tMeet = m.back().t; for (auto& x : m) J->m.dv += length(x.dv); J->ok = std::isfinite(J->m.dv + J->m.tMeet); } if (!J->ok) J->ok = meet(b, t, r, u, a, w, h, J->m); J->done = true; }, true);
}
void MapView::Impl::fix() { // retoca el rumbo para pasar por el objetivo a la altura elegida
    recalc(true); BodyId b; double t; dvec3 r, v; if (!canEdit()) { addNode(NAN); return; } if (!C || nav.body < 0 || !chain(b, t, r, v)) return; double ta = NAN; for (auto& m : C->mk) if ((m.k == Mk::Enter && m.to == nav.body) || (m.k == Mk::Near)) ta = m.t + (m.k == Mk::Enter ? (nav.body == MOON ? .5 : 1.) * DAY : 0);
    TripReq q; q.b = b; q.t = t; q.r = r; q.v = v; q.orbit = true; q.to = (BodyId)nav.body; TripPlan p; if (tAlt <= 0) tAlt = nav.body == EARTH ? entryAlt(EARTH) : parkAlt(q.to); bool ok = std::isfinite(ta) && tripTrim(q, t + (ap.nodes.empty() ? 600 : 3600 * 6), ta, tAlt, p); if (!ok) { Maneuver m; double x = NAN; if (planTransfer(b, t, r, v, q.to, m, &x) && length(m.dv) < 1500) { p.mv = m; ok = true; } }
    if (ok) { addNode(p.mv.t, p.mv.dv); A.toast(strf(T("Retoque planeado: %s", "Correction planned: %s"), speed(length(p.mv.dv)).c_str()), "crosshair", th::ok); } else { A.toast(T("Desde acá no se puede corregir. Planeá el viaje de nuevo", "Can't correct from here. Plan the trip again"), "triangle-alert", th::warn, 5); A.sound(Snd::UiError, .5f); }
}

void MapView::Impl::solo() { // el piloto de viaje sigue desde lo que ya hay: maniobras puestas, o la nave ya en camino
    recalc(true); Vessel* v = W.active(); if (!v || nav.body < 0) return; if (!canEdit()) { addNode(NAN); return; } double ta = NAN; if (C) for (auto& m : C->mk) if ((m.k == Mk::Enter && m.to == nav.body) || m.k == Mk::Near) ta = m.t + (m.k == Mk::Enter ? (nav.body == MOON ? .6 : 1.) * DAY : 0); if (!std::isfinite(ta)) { A.toast(T("Con este rumbo la nave no llega. Planeá el viaje primero", "The ship does not get there on this course. Plan the trip first"), "triangle-alert", th::warn, 5); A.sound(Snd::UiError, .5f); return; }
    const BodyId b = (BodyId)nav.body; if (tAlt <= 0) tAlt = b == EARTH ? entryAlt(EARTH) : parkAlt(b); TripPlan p; p.tArr = ta; if (!ap.nodes.empty()) nav.voy.leave(W, *v, ap, nav.warpTo, b, p, tAlt, brake); else nav.voy.follow(W, *v, nav.warpTo, b, ta, tAlt, brake); W.paused = false; A.toast(T("El piloto de viaje se encarga hasta llegar", "The trip pilot takes it from here"), "navigation", th::ok, 5);
}

// ---------- Lo que ve la escena de vuelo ----------
bool MapView::Impl::back() { if (grab) { if (grab < 7 && sel >= 0) ap.nodes[(size_t)sel].dv = grabV; else if (sel >= 0) ap.nodes[(size_t)sel].t = grabT; grab = 0; return true; } if (menuOn) { menuOn = false; A.sound(Snd::UiBack, .5f); return true; } if (tripOpen) { tripOpen = false; if (trip) trip->stop = true; A.sound(Snd::UiBack, .5f); return true; } return false; }
MapView::MapView(App& a, World& w, Autopilot& ap, Nav& n) : i_(new Impl(a, w, ap, n, *this)) {} MapView::~MapView() = default;
void MapView::open() {
    Impl& I = *i_; Vessel* v = I.W.active(); I.cut = true; I.menuOn = I.press = I.rot = I.tripOpen = false; I.grab = I.hotH = 0; I.lastT = NAN; I.lastM = Ui::get().mouse; I.sel = I.ap.nodes.empty() ? -1 : 0; I.last = nullptr; I.C = nullptr; I.recalc(true);
    bool fresh = !I.opened || (v && I.homeB != v->body) || (I.look.ship && !I.W.find(I.look.ship)) || (v && !I.look.ship && I.look.b != v->body && I.look.b != SUN && I.look.b != body(v->body).parent); if (fresh) { // primera vez: el astro que manda, con toda la orbita a la vista y del lado iluminado
        BodyId b = v ? v->body : EARTH; const Body& B = body(b); I.opened = false; dvec3 d(1, 0, 0); double r = B.radius * 1.35; if (v && b != SUN) { Elements e = elements(B.mu, v->r, v->v); d = v->r; if (!I.landed(*v)) r = clampv(e.e < 1 && e.ra < B.soi ? maxv(e.ra, B.radius * 1.12) : length(v->r) * 1.2, B.radius * 1.12, B.soi); else r = B.radius * .9; } else if (b == SUN) r = maxv(v ? length(v->r) : 0., 1.6e11); I.about = b; I.foc = bodyPos(b, I.W.t); I.center({0, b}, I.fit(r));
        if (b != SUN) { dvec3 S = normalize(bodyPos(b, I.W.t) * -1.), m = normalize(d) + S * .85; if (length(m) < .2) m = anyPerp(S); I.face(b, m, I.yaw, I.pitch); } else { I.yaw = -.6; I.pitch = .9; } I.opened = true; }
    if (v) I.homeB = v->body; I.camera(0);
}
void MapView::close() { Impl& I = *i_; I.A.in.pressed[key::Esc] = false; I.grab = 0; I.menuOn = I.press = I.rot = false; if (I.trip) I.trip->stop = true; if (I.trip && !I.trip->done) { I.trip = nullptr; I.tripOpen = false; } Vessel* v = I.W.active(); if (v && I.loading && length(I.at(I.loadB) - I.at(v->body) - v->r) < 12 * body(I.loadB).soi) I.join(); }
void MapView::update(double dt) { i_->update(dt); } void MapView::frame(FrameDesc& f) { i_->frame(f); } void MapView::ui() { i_->ui(); } bool MapView::back() { bool r = i_->back(); if (r) i_->A.in.pressed[key::Esc] = false; return r; }   // el Escape que cerro algo del mapa no tiene que abrir ademas la pausa

} // namespace ig

// Ignis — mapa: estado interno que comparten la camara y el trayecto (map.cpp) y el dibujo y los paneles (map_ui.cpp).
#pragma once
#include "game/map.h"
#include "game/map_plan.h"

namespace ig {

enum class Mk : u8 { Ap, Pe, Air, Hit, Enter, Leave, An, Dn, Near };
struct MarkX { Mk k = Mk::Ap; int leg = 0; double t = 0, nu = 0, alt = 0, v = 0, x = 0; BodyId to = NO_BODY; dvec3 p, q, dir; bool plan = false; };   // v: velocidad (Near: relativa); x: angulo entre planos o distancia; p: lugar respecto del astro del tramo; q: donde esta el objetivo; dir: lugar del choque en el marco fijo
struct Aim { int k = 0; u32 ship = 0; BodyId b = NO_BODY, c = NO_BODY; double t = 0; dvec3 r, v; bool same(const Aim& o) const { return k == o.k && ship == o.ship && b == o.b && c == o.c; } };                      // objetivo; k: 1 astro b, 2 nave que gira alrededor de c
struct Calc { u32 ship = 0; BodyId b = EARTH; double t = 0; dvec3 r, v; std::vector<Maneuver> mv; Aim aim; bool track = false; mapa::Course c; std::vector<MarkX> mk; std::vector<dvec3> path; };                  // lo que calcula el otro hilo; path: traza sobre el suelo (marco fijo)
struct Trip { mapa::TripReq q; mapa::TripMap map; bool ok = false, planOk = false; std::atomic<bool> done{false}, stop{false}, planBusy{false}, planDone{false}; std::atomic<float> prog{0}; mapa::TripPlan plan; bool solo = false; };
struct Meeting { bool ok = false; std::atomic<bool> done{false}; mapa::Meet m; };

enum class Pk : u8 { None, Orbit, Mark, Node, Ship, Body, Place, Ground };
struct Pick { Pk k = Pk::None; int i = 0; u32 id = 0; BodyId b = NO_BODY; double t = NAN; dvec3 dir; vec2 s; float r = 12, d = 1e9f; };   // i: tramo, marca, nodo o lugar; dir: suelo en el marco fijo

struct MapView::Impl {
    App& A; World& W; Autopilot& ap; Nav& nav; MapView& M;
    Impl(App& a, World& w, Autopilot& p, Nav& n, MapView& m) : A(a), W(w), ap(p), nav(n), M(m) {} ~Impl();
    // ---- camara ----
    struct Look { u32 ship = 0; BodyId b = EARTH; bool operator==(const Look& o) const { return ship == o.ship && (ship || b == o.b); } } look;
    double yaw = .6, pitch = .42, lg = 16, lz = 16, D = 2e7; dvec3 up{0, 0, 1}, foc, off; double s = 1, sd = 1, d0 = 0, bump = 0, lastT = NAN; BodyId about = EARTH, shown = NO_BODY; mapa::Cam cam; bool opened = false, cut = true, turn = false; double yawT = 0, pitchT = 0; vec2 lastM; void face(BodyId b, const dvec3& m, double& y, double& p) const;
    dvec3 focusPos() const; double base(const Look& l) const; double fit(double r) const { return r * 2.75; } void range(const Look& l, double& lo, double& hi) const; void center(const Look& l, double dist = 0); void cycle(int d); void camera(double dt);
    bool loading = false; BodyId loadB = NO_BODY; std::shared_ptr<std::atomic<bool>> loadOk; void ensure(BodyId b); void join();   // relieve de un astro nuevo, en otro hilo
    // ---- trayecto ----
    struct Shared { std::mutex m; std::shared_ptr<Calc> out; std::atomic<bool> busy{false}; }; std::shared_ptr<Shared> sh = std::make_shared<Shared>(); std::shared_ptr<Calc> C, last; double tLast = -1;
    bool landed(const Vessel& v) const { return v.held || v.rail || v.rest || v.fl.ground || v.fl.water; } bool flying() const { Vessel* v = W.active(); return v && !landed(*v); } Aim aimNow() const; void recalc(bool sync); void accept(std::shared_ptr<Calc> c);
    double when(const MarkX& m) const; dvec3 anchor(int leg) const; const mapa::LegX* leg(int i) const { return C && i >= 0 && i < (int)C->c.legs.size() ? &C->c.legs[(size_t)i] : nullptr; }
    // ---- maniobras ----
    int sel = -1, grab = 0, hotH = 0, step = 1; bool rot = false; vec2 grabM, grabD; dvec3 grabV; double grabT = 0, holdT = 0; bool canEdit() const; int addNode(double t, const dvec3& dv = dvec3(0)); void delNode(int i); void setTime(int i, double t); bool chain(BodyId& b, double& t, dvec3& r, dvec3& v) const; void exec(); void warpTo(double t); void quick(int k);
    // ---- viajes ----
    std::shared_ptr<Trip> trip; bool tripOpen = false, brake = true, texOk = false, chainTrip = false, tFree = true; int ti = -1, tj = -1; double tAlt = 0; Texture tex; float cLo = 0, cHi = 1; void planTrip(BodyId to); void tripTex(); void tripMake(bool best, bool solo = false); void solo(); void tripPoll(); void fix(); void pickBest(bool soon);
    std::shared_ptr<Meeting> meetJob; bool hurry = false; void planMeet();
    // ---- dibujo y raton ----
    mapa::Spots spots; Pick hov, cand, menu; bool menuOn = false, press = false, moved = false, track = false; vec2 pressAt, menuAt, clickM; double clickT = -9, qAlt = 0, now_ = 0; BodyId qB = NO_BODY, nodeB = NO_BODY, homeB = NO_BODY; std::vector<mapa::Trace> tr; mapa::Trace tmp; std::vector<mapa::Ball> balls; BodyId big = NO_BODY;                                           // big: el astro grande de la vista, sobre el que se puede elegir un lugar
    Rect leftR, rightR, botR, menuR, chart; bool over() const { const Ui& u = Ui::get(); for (const Rect* r : {&leftR, &rightR, &botR}) if (r->w > 0 && r->in(u.mouse)) return true; return u.wantMouse || (menuOn && menuR.in(u.mouse)) || Rect{u.W / 2 - 262, 14, 524, 62}.in(u.mouse); }   // over: el raton esta sobre un panel (sin esperar al cuadro siguiente)
    float leftH = 200, rightH = 200, tripH = 420; int holdId = 0; bool holdRep = false; BurnPlan plan; double planT = -9;                                   // paneles: el alto se ajusta solo al contenido del cuadro anterior
    struct Ell { mapa::Conic c; double t = NAN; }; Ell ell[BODY_COUNT]; Texture disc[BODY_COUNT]; dvec3 discL[BODY_COUNT]; dvec3 siteD, landD; BodyId siteB = NO_BODY, landB = NO_BODY; double siteH = 0, siteS = 0, landH = 0, landS = 0;   // suelo del menu abierto y del lugar elegido
    dvec3 at(BodyId b) const { return bodyPos(b, W.t); } float px(BodyId b) const { return (float)cam.px(at(b), body(b).radius); } bool ground(BodyId b, const dvec3& d, double& h, double& slope); std::string nearPlace(BodyId b, const dvec3& d) const; vec4 legCol(const mapa::LegX& l, int i) const;
    void offer(Pick p, float d); void trace(const mapa::Conic& c, const dvec3& o, double a, double b, double tol, int n, mapa::Trace& t, bool occl = true); void stroke(const mapa::Trace& t, vec4 c, float w, bool plan, float dim, bool grad, bool back = true); void chevrons(const mapa::Conic& c, const dvec3& o, double a, double b, vec4 col); void text(float x, float y, const std::string& s, float sz, vec4 c, Fnt f, Al a = Al::L); bool label(vec2 p, const std::string& s, vec4 c, float sz, float gap, vec2 dir); void pill(vec2 p, vec2 dir, const char* ico, const std::string& s, vec4 c, float al, Pick pk); void sprite(BodyId b, vec2 p, float r); void limb(const dvec3& c, double R, vec4 col, float w, int mode); int hold(const Rect& r, const char* ic, int id, bool en);
    void drawStars(); void drawBodies(); void drawOthers(); void drawOrbit(); void drawPlaces(); void drawShip(); void drawNodes(); void hoverCard(); void doMenu(); void leftPanel(); void rightPanel(); void tripPanel(); void bottom(); void input(); void click(const Pick& p); void ui(); void frame(FrameDesc& f); void update(double dt); bool back();
};

// Nombres con su articulo: "de la Tierra", "a Marte".
const char* deB(BodyId b); const char* aB(BodyId b); const char* laB(BodyId b);
std::string place(double lat, double lon);                                          // 12,3° N  45,6° O

} // namespace ig

// Ignis — las dos escenas de pelicula de la historia: la noche del principio y el final. El cohete que se ve sube de verdad, con su piloto automatico.
#include "game/story.h"
#include "game/craftview.h"
#include "game/flight.h"
#include "game/person.h"

namespace ig {

class Cine : public Scene {
    App& A = App::get(); World& W = App::get().world; int which_; double t_ = 0, T0_ = 0; SiteDef yard_; SiteFrame fr_; bool ok_ = false, out_ = false; Autopilot ap_; dvec3 cam_, look_, foot_; dquat br_; std::string keep_; u32 id_ = 0; int shot_ = -1; double fov_ = 50;
    static constexpr double PREVIO = 30; double fin() const { return which_ ? 46 : 44.2; }   // PREVIO: segundos que el cohete ya lleva subiendo cuando empieza la escena
    // Tomas: 0 el patio desde atras; 1 el cohete de cerca, contra el horizonte encendido; 2 las caras; 3 otra vez desde atras, mas abajo y mas abierto.
    static int shotAt(double t) { return t < 13 ? 0 : t < 22.5 ? 1 : t < 31 ? 2 : 3; }
    dvec3 ground(const dvec3& p, double h) const { dvec3 n = normalize(fr_.at(p)); return n * (body(EARTH).radius + Terrain::get().surfaceAlt(EARTH, n) + h); }
public:
    explicit Cine(int w) : which_(w) {}
    void enter() override {
        const Place *p = A.place("patio"), *q = A.place("complejo"); if (!p || !q) { finish(); return; }
        { Json j = W.save(); keep_ = j.dump(0); } ok_ = yard_.load(p->site, p->ground); Terrain::get().load(EARTH); fr_ = siteFrame(EARTH, p->lat, p->lon, p->yaw, ok_ ? yard_.r1 : 0, ok_ ? yard_.r2 : 0); { std::vector<Obra> ob; if (ok_) ob.push_back(siteWorks(yard_, fr_, EARTH)); setObras(std::move(ob)); } W.vessels.clear(); T0_ = W.t;
        W.t = timeForHour(EARTH, p->lon, W.t, which_ ? 18.55 : 18.62); W.wx.wind = .1; A.fxClouds = .16f; Fx::get().reset(); CraftView::get().reset();   // media hora larga despues de que se fue el sol: el cielo queda azul y arriba todavia hay luz
        Craft c; for (auto& f : A.crafts()) if (f.stock && f.cat != "historia" && f.cat != "inventos" && f.level >= 3 && f.len > 20 && f.len < (which_ ? 130 : 95) && f.width < f.len * .4 && f.craft.stages() > 1) { c = f.craft; std::string n = f.path.substr(f.path.find_last_of("/\\") + 1); if (n.rfind(which_ ? "gigante" : "condor1.", 0) == 0) break; }
        if (c.parts.empty()) { finish(); return; }
        LaunchSite s; s.body = EARTH; s.lat = q->lat; s.lon = q->lon; s.yaw = q->yaw; Vessel* v = W.launch(c, s, 1); if (!v) { finish(); return; }
        id_ = v->id; W.focus = id_; W.failures = false; ApParams ap; ap.alt = 250000; ap.inc = 28.6 * DEG; ap_.start(AP::Ascent, ap, W, *v); v->release = true; W.ignition(*v);
        for (double t = 0; t < PREVIO; t += 1 / 30.) { Vessel* k = W.find(id_); if (!k) break; ap_.update(W, *k, 1 / 30.); W.update(1 / 30.); W.events.clear(); }
        br_ = bodyRot(EARTH, W.t); Audio::get().stopWorld(); Audio::get().music(which_ ? Audio::Track::Triumph : Audio::Track::Neighborhood); foot_ = ok_ ? yard_.stand : dvec3(0); cut(0);
    }
    void cut(int n) {
        shot_ = n; Renderer::get().resetHistory(); fov_ = n == 1 ? 34 : n == 2 ? 30 : n == 3 ? 60 : 46; if (n == 0) cam_ = ground(foot_ + dvec3(-7.8, -1.3, 0), 1.45); else if (n == 2) cam_ = ground(foot_ + dvec3(.1, .9, 0), 1.35); else if (n == 3) cam_ = ground(foot_ + dvec3(-6.9, .12, 0), .62);
        if (Vessel* v = W.find(id_)) look_ = aim(rotInv(br_, v->r)); else look_ = normalize(fr_.B * dvec3(1, .05, .1));
    }
    dvec3 aim(const dvec3& c) const {                                // hacia donde mira la camara en esta toma; c: el cohete
        dvec3 up = normalize(cam_); if (shot_ == 1) { const Vessel* v = App::get().world.find(id_); return normalize(c - normalize(c) * ((v ? maxv(v->len, 10.) : 40) * .17) - cam_); } /* un poco por debajo del cohete, para que entre la llama */ if (shot_ == 2) return normalize(ground(foot_ + dvec3(-3.3, .12, 0), 1.42) - cam_);
        dvec3 d = normalize(c - cam_), h = normalize(d - up * dot(d, up)); double el = std::asin(clampv(dot(d, up), -1., 1.)), a = clampv(el * (shot_ == 3 ? .72 : .62), 3 * DEG, 40 * DEG); return h * std::cos(a) + up * std::sin(a);
    }
    void leave() override { Audio::get().stopWorld(); Fx::get().reset(); if (!keep_.empty()) { Json j; if (Json::parse(keep_, j)) W.load(j); } else W.vessels.clear(); A.simRules(); if (T0_ > 0 && keep_.empty()) W.t = T0_; }
    void finish() { if (out_) return; out_ = true; A.go(makeStory()); }
    void back() override { finish(); }
    void update(double dt) override {
        t_ += dt; if (out_) return; Vessel* v = W.find(id_); if (v) { ap_.update(W, *v, dt); W.update(dt); v = W.find(id_); } br_ = bodyRot(EARTH, W.t); Fx::get().events(W, W.events); W.events.clear(); CraftView::get().tick(W, dt);
        if (int n = shotAt(t_); n != shot_ && id_) cut(n);
        if (v) {
            dvec3 c = rotInv(br_, v->r); if (shot_ == 1) { dmat3 E = enuBasis(normalize(c)); double u = clampv((t_ - 13) / 9.5, 0., 1.), L = maxv(v->len, 10.); cam_ = c + (E.c[0] * (3.0 - .5 * u) + E.c[1] * (-1.6 + .9 * u) - E.c[2] * (.66 - .35 * u)) * L; }   // del lado del mar: atras queda el horizonte donde se fue el sol
            dvec3 g = aim(c); look_ = shot_ == 0 || shot_ == 3 ? normalize(look_ + (g - look_) * minv(1., dt * .8)) : g;
            Audio& S = Audio::get(); dvec3 up = normalize(cam_); Audio::Listener l; l.pos = cam_; l.fwd = look_; l.up = up; l.air = 1; l.c = 343; l.zen = up; l.h = 1.4f; S.listener(l);
            if (v->powered()) { Audio::Engine e; e.key = 77; e.pos = c; e.dir = -(br_.conj() * v->nose()); e.vel = {}; e.thrust = (float)v->curThrust; e.throttle = 1; e.de = 3; e.ve = 2900; e.kind = EK_LIQUID; S.engine(e); }
            if (shot_ != 1) { Audio::Loop k; k.key = 1; k.kind = L_CRICKETS; k.level = .6f; k.ui = true; S.loop(k); k.key = 2; k.kind = L_BREEZE; k.level = .3f; S.loop(k); }
        }
        Fx::get().update(W, EARTH, br_, cam_, dt); if (t_ > fin() || ((A.in.mpressed[1] || A.in.pressed[key::Space] || A.in.pressed[key::Enter]) && t_ > 1)) finish();
    }
    void frame(FrameDesc& f) override {
        Renderer& R = Renderer::get(); f.view.pos = cam_; f.view.fwd = look_; f.view.up = normalize(cam_); f.view.fov = fov_ * DEG; f.view.zn = .1; f.body = EARTH; f.time = W.t; f.clouds = .16f; f.shadowR = shot_ == 1 ? 60 : 30; f.wind = fr_.B * dvec3(1, .4, 0);
        if (ok_ && shot_ != 1) { SiteState s; s.lamps = .5f; drawSite(R, yard_, fr_, s); }
        if (shot_ != 1) {
            double el = 0; if (Vessel* v = W.find(id_)) { dvec3 c = rotInv(br_, v->r), d = normalize(c - cam_); el = std::asin(clampv(dot(d, normalize(cam_)), -1., 1.)); }
            auto who = [&](const char* m, dvec3 p, double yaw, double sz, u64 k) { PersonPose ps = poseStand(t_ + (double)k); ps.headPitch += (float)clampv(.06 + el * .8, 0., .6); drawPerson(R, m, ground(foot_ + p, 0), fr_.q * dquat::axisAngle({0, 0, 1}, yaw - PI / 2), ps, 0x7200 + k * 32, true, .35f, sz); };
            who("vecino_b", {-3.4, .7, 0}, .05, 1, 1); if (!which_) who("vecino_c", {-3.2, -.45, 0}, .05, .72, 2); else { who("ingeniera", {-3.1, -.5, 0}, .1, 1, 2); who("tecnico", {-2.7, -1.7, 0}, .15, 1, 3); who("vecino_a", {-3.6, 1.9, 0}, -.05, 1, 4); }
        }
        if (shot_ == 2) { LightDef l; l.pos = ground(foot_ + dvec3(2.2, .9, 0), 3.6); l.color = vec3(1.f, .70f, .40f) * .075f; l.radius = 16; R.add(l); }   // el resplandor del cohete en las caras
        for (auto& v : W.vessels) if (v && v->body == EARTH) { double d = length(rotInv(br_, v->r) - cam_); CraftView::get().draw(R, W, *v, br_, f.view.fov / 1080 * d * 1.5); }
        Fx::get().draw(R, f, W, br_); skyFrame(f, R, EARTH, W.t);
    }
    void ui() override {
        struct Cap { double a, b; const char *es, *en; };
        static const Cap C0[] = {{2, 9, "Calle de los Robles, a veintidós kilómetros de la costa.", "Oak Street, fourteen miles from the coast."}, {13.5, 21, "Esa noche nadie te mandó a dormir.", "That night nobody sent you to bed."}, {23, 30, "El ruido llegó un minuto después que la luz.", "The sound arrived a minute after the light."}, {32, 40, "Al otro día buscaste una botella vacía.", "The next day you went looking for an empty bottle."}};
        static const Cap C1[] = {{2, 9, "Calle de los Robles, a veintidós kilómetros de la costa.", "Oak Street, fourteen miles from the coast."}, {13.5, 21, "Adentro van cuatro personas y una bandera cosida a mano.", "Inside are four people and a hand-sewn flag."}, {23, 30, "El mismo patio. Las mismas palmeras.", "The same backyard. The same palm trees."}, {32, 40, "Esta vez, el puntito que sube es tuyo.", "This time, the little dot going up is yours."}};
        Ui& u = Ui::get(); float bar = 96; u.rect({0, 0, u.W, bar}, rgb(0, 1)); u.rect({0, u.H - bar, u.W, bar}, rgb(0, 1)); const Cap* C = which_ ? C1 : C0;
        for (int i = 0; i < 4; i++) if (t_ > C[i].a && t_ < C[i].b) { float a = (float)minv(1., minv(t_ - C[i].a, C[i].b - t_)); u.text(u.W / 2, u.H - bar + 32, T(C[i].es, C[i].en), 26, fade(th::txt, a), Fnt::R, Al::C); }
        if (t_ < 1.5) u.rect({0, 0, u.W, u.H}, rgb(0, (float)(1 - t_ / 1.5)));
        if (t_ > 40) { float a = (float)clampv((t_ - 40) / 4., 0., 1.); u.rect({0, 0, u.W, u.H}, rgb(0, a)); if (which_) u.text(u.W / 2, u.H * .44f, T("DEL PATIO A MARTE", "BACKYARD TO MARS"), 84, fade(th::acc, a), Fnt::CB, Al::C); }
        u.text(u.W - 30, u.H - 36, T("Espacio: saltar", "Space: skip"), 14, rgb(0xffffff, .35f), Fnt::R, Al::R);
    }
};
std::unique_ptr<Scene> makeCine(int which) { return std::make_unique<Cine>(which); }

} // namespace ig

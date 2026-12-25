// Ignis — menu principal: una plataforma de verdad al atardecer de fondo, y los accesos al taller, las partidas y las opciones.
#include "game/app.h"

namespace ig {

class Menu : public Scene {
    App& A = App::get(); SiteDef site_; SiteFrame fr_; bool okSite_ = false, set_ = false, load_ = false, cred_ = false, places_ = false; double t_ = 0, time0_ = 0; Craft craft_; int panel_ = 0; std::string credits_; float credH_ = 0;
public:
    void enter() override {
        okSite_ = site_.load("complejo"); const Place* p = A.place("complejo"); double la = p ? p->lat : 28.6 * DEG, lo = p ? p->lon : -80.6 * DEG; Terrain::get().load(EARTH); fr_ = siteFrame(EARTH, la, lo, p ? p->yaw : 0, site_.r1, site_.r2); time0_ = timeForSun(EARTH, la, lo, A.world.t, 5 * DEG, true);
        for (auto& c : A.crafts()) if (c.stock && c.len > 40 && c.len < 95) { craft_ = c.craft; if (c.len > 50) break; } Audio::get().stopWorld(); Audio::get().music(Audio::Track::Menu); Fx::get().reset(); Renderer::get().resetHistory();
    }
    void update(double dt) override { t_ += dt; }
    void frame(FrameDesc& f) override {
        double a = -2.2 + std::sin(t_ * .021) * .32, r = 118 + 10 * std::sin(t_ * .037); dvec3 o = okSite_ ? site_.stand : dvec3(), c = o + dvec3(std::cos(a) * r, std::sin(a) * r, 9 + 5 * std::sin(t_ * .05)), l = o + dvec3(8, 10, 31);
        f.view.pos = fr_.at(c); f.view.fwd = normalize(fr_.at(l) - f.view.pos); f.view.up = fr_.B.c[2]; f.view.fov = 44 * DEG; f.clouds = .45f; f.shadowR = 70; f.body = EARTH; f.time = time0_; Renderer& R = Renderer::get(); if (okSite_) { SiteState st; st.lamps = 1; st.crewArm = 0; drawSite(R, site_, fr_, st); }
        if (!craft_.parts.empty()) { dvec3 lo, hi; craft_.bounds(lo, hi); std::vector<MeshDraw> ds; for (auto& p : craft_.parts) { Pose s; drawPart(ds, refOf(p, fr_.at(o - dvec3(0, 0, lo.z)), fr_.q), s, (5ull << 40) | ((u64)p.uid << 11), 0); } for (auto& d : ds) R.add(d); }
        skyFrame(f, R, EARTH, time0_);
    }
    void back() override { if (set_) set_ = false; else if (load_) load_ = false; else if (cred_) cred_ = false; else if (places_) places_ = false; else A.ask(1); }
    void ui() override {
        Ui& u = Ui::get(); u.grad({0, 0, 760, u.H}, rgb(0x070a0d, .86f), rgb(0x070a0d, 0), true); float x = 92, y = u.H * .20f; u.text(x, y, T("DEL PATIO", "BACKYARD"), 104, th::txt, Fnt::CB); u.text(x, y + 88, T("A MARTE", "TO MARS"), 104, th::acc, Fnt::CB); u.text(x + 3, y + 204, T("Armá cohetes de verdad. Volalos. Rompelos. Volvé a armarlos.", "Build real rockets. Fly them. Break them. Build them again."), 19, th::dim);
        y += 262; const float w = 380, h = 54; auto item = [&](const char* s, const char* ic, bool main = false, bool en = true) { Rect r{x, y, w, h}; y += h + 8; return u.button(r, s, main ? Btn::Main : Btn::Ghost, ic, false, en, 21); };
        if (item(T("Taller de cohetes", "Rocket workshop"), "wrench", true)) A.go(makeEditor()); if (item(T("Lanzar un cohete ya armado", "Launch a ready-made rocket"), "rocket")) { extern bool gOpenLibrary; gOpenLibrary = true; A.go(makeEditor()); }
        bool sh = false; for (auto& v : A.world.vessels) if (v && !v->debris) sh = true; if (item(T("Seguir una nave en vuelo", "Follow a ship in flight"), "satellite", false, sh)) { FlightStart s; s.resume = true; A.go(makeFlight(std::move(s))); } if (item(T("Partidas guardadas", "Saved games"), "folder-open")) load_ = true;
        if (item(T("Opciones", "Settings"), "settings")) set_ = true; if (item(T("Créditos", "Credits"), "users")) cred_ = true; if (item(T("Salir", "Quit"), "log-out")) A.ask(1); u.text(x, u.H - 44, T("Versión 1.0 · modo libre", "Version 1.0 · free mode"), 14, th::faint);
        if (set_) A.settingsUi(set_); if (load_) loads(); if (cred_) credits(); if (A.confirm(1, T("¿Salir del juego?", "Quit the game?"), T("Lo que esté en vuelo queda guardado solo.", "Anything in flight is saved automatically."), T("Salir", "Quit"))) { A.saveWorld("autoguardado"); A.quit(); }
    }
    void loads() {
        Ui& u = Ui::get(); u.layer(20); Rect r; if (A.window(r, 720, 620, T("Partidas guardadas", "Saved games"), "folder-open", &load_)) { auto v = A.saves(); if (v.empty()) u.wrap(r, T("Todavía no hay partidas. En vuelo, F5 guarda al instante y el juego guarda solo cada vez que volvés al taller.", "No saves yet. In flight, F5 saves instantly and the game saves by itself whenever you return to the workshop."), 18, th::dim); float off = u.scroll("partidas", r, v.size() * 64.f); for (size_t i = 0; i < v.size(); i++) { u.push((int)i); Rect q{r.x, r.y + i * 64.f - off, r.w - 14, 56}; u.rect(q, u.hover(q) ? th::over : th::box, 5); u.textIn({q.x + 18, q.y + 4, q.w, 28}, v[i].first, 19, th::txt, Fnt::M); u.textIn({q.x + 18, q.y + 28, q.w, 22}, v[i].second, 14, th::faint, Fnt::Mono); if (u.button({q.r() - 132, q.y + 9, 120, 38}, T("Cargar", "Load"), Btn::Main)) { if (A.loadWorld(v[i].first)) { load_ = false; FlightStart s; s.resume = true; bool any = false; for (auto& w : A.world.vessels) if (w && !w->debris) any = true; if (any) A.go(makeFlight(std::move(s))); else A.toast(T("Partida cargada", "Save loaded"), "check", th::ok); } else A.toast(T("No se pudo leer esa partida", "That save could not be read"), "triangle-alert", th::bad); } u.pop(); } u.endScroll(); }
        u.layer(0);
    }
    void credits() {
        Ui& u = Ui::get(); u.layer(20); Rect r; if (credits_.empty()) { std::string s; if (fs::readText(fs::data(gLang ? "creditos_en.txt" : "creditos.txt"), s)) credits_ = s; else credits_ = T("Juego y motor propios. Física, modelos, sonido y planetas hechos para este proyecto con datos públicos de agencias espaciales.", "Own game and engine. Physics, models, sound and planets made for this project with public data from space agencies."); }
        if (A.window(r, 900, 760, T("Créditos", "Credits"), "users", &cred_)) { float off = u.scroll("cred", r, credH_ + 20); credH_ = u.wrap({r.x, r.y - off, r.w - 20, 0}, credits_, 17, th::dim, Fnt::R, 1.45f); u.endScroll(); } u.layer(0);
    }
};
bool gOpenLibrary = false;
std::unique_ptr<Scene> makeMenu() { return std::make_unique<Menu>(); }

} // namespace ig

// Ignis — menu principal: una plataforma de verdad al atardecer de fondo, y los accesos al taller, las partidas y las opciones.
#include "game/abierto.h"
#include "game/story.h"
#include "plat/steam.h"
#include "plat/system.h"

namespace ig {

class Menu : public Scene {
    App& A = App::get(); SiteDef site_; SiteFrame fr_; bool okSite_ = false, set_ = false, load_ = false, cred_ = false, places_ = false, ach_ = false, guide_ = false; double t_ = 0, time0_ = 0; Craft craft_; std::string credits_, who_; float credH_ = 0; bool story_ = false; int kill_ = 0; std::vector<std::pair<std::string, Json>> slots_;
public:
    void enter() override {
        okSite_ = site_.load("complejo"); const Place* p = A.place("complejo"); double la = p ? p->lat : 28.6 * DEG, lo = p ? p->lon : -80.6 * DEG; Terrain::get().load(EARTH); fr_ = siteFrame(EARTH, la, lo, p ? p->yaw : 0, site_.r1, site_.r2); time0_ = timeForSun(EARTH, la, lo, A.world.t, 5 * DEG, true);
        { std::vector<const CraftFile*> v; for (auto& c : A.crafts()) if (c.stock && c.len > 48 && c.len < 95 && c.width < c.len * .3) v.push_back(&c); if (!v.empty()) craft_ = v[A.test ? 0 : (size_t)(std::fmod(nowSeconds() * 1e3, 1e9)) % v.size()]->craft; }   // cada vez espera otro en la plataforma
        Audio::get().stopWorld(); Audio::get().music(Audio::Track::Menu); Fx::get().reset(); Renderer::get().resetHistory();
    }
    void update(double dt) override { t_ += dt; }
    void frame(FrameDesc& f) override {
        double a = -2.2 + std::sin(t_ * .021) * .32, r = 118 + 10 * std::sin(t_ * .037); dvec3 o = okSite_ ? site_.stand : dvec3(), c = o + dvec3(std::cos(a) * r, std::sin(a) * r, 9 + 5 * std::sin(t_ * .05)), l = o + dvec3(8, 10, 31);
        f.view.pos = fr_.at(c); f.view.fwd = normalize(fr_.at(l) - f.view.pos); f.view.up = fr_.B.c[2]; f.view.fov = 44 * DEG; f.clouds = .45f; f.shadowR = 70; f.body = EARTH; f.time = time0_; Renderer& R = Renderer::get(); if (okSite_) { SiteState st; st.lamps = 1; st.crewArm = 0; drawSite(R, site_, fr_, st); }
        if (!craft_.parts.empty()) { dvec3 lo, hi; craft_.bounds(lo, hi); std::vector<MeshDraw> ds; for (auto& p : craft_.parts) { Pose s; drawPart(ds, refOf(p, fr_.at(o - dvec3(0, 0, lo.z)), fr_.q), s, (5ull << 40) | ((u64)p.uid << 11), 0); } for (auto& d : ds) R.add(d); }
        skyFrame(f, R, EARTH, time0_);
    }
    void back() override { if (set_) set_ = false; else if (load_) load_ = false; else if (cred_) cred_ = false; else if (ach_) ach_ = false; else if (guide_) guide_ = false; else if (places_) places_ = false; else if (story_) story_ = false; else A.ask(1); }
    void ui() override {
        Ui& u = Ui::get(); u.grad({0, 0, 900, u.H}, rgb(0x070a0d, .93f), rgb(0x070a0d, 0), true); float x = 92, y = u.H * .20f; u.text(x, y, T("DEL PATIO", "BACKYARD"), 104, th::txt, Fnt::CB); u.text(x, y + 88, T("A MARTE", "TO MARS"), 104, th::acc, Fnt::CB); u.text(x + 3, y + 204, T("Armá cohetes de verdad. Volalos. Rompelos. Volvé a armarlos.", "Build real rockets. Fly them. Break them. Build them again."), 19, th::txt);
        y += 252; const float w = 400, h = 47; auto item = [&](const char* s, const char* ic, bool main = false, bool en = true) { Rect r{x, y, w, h}; y += h + 6; return u.button(r, s, main ? Btn::Main : Btn::Ghost, ic, false, en, 21); };
        if (item(T("Modo historia", "Story mode"), "book-open", true)) { story_ = true; slots_ = Story::get().slots(); kill_ = 0; } if (item(T("Mundo abierto: manejar por la Tierra", "Open world: drive the Earth"), "globe")) A.go(makeLugares()); if (item(T("Modo libre: taller", "Free mode: workshop"), "wrench")) A.go(makeEditor()); if (item(T("Lanzar un cohete ya armado", "Launch a ready-made rocket"), "rocket")) { extern bool gOpenLibrary; gOpenLibrary = true; A.go(makeEditor()); }
        bool sh = false; for (auto& v : A.world.vessels) if (v && !v->debris) sh = true; if (item(T("Seguir una nave en vuelo", "Follow a ship in flight"), "satellite", false, sh)) { FlightStart s; s.resume = true; A.go(makeFlight(std::move(s))); } if (item(T("Partidas guardadas", "Saved games"), "folder-open")) load_ = true;
        if (item(T("Cómo se juega", "How to play"), "graduation-cap")) guide_ = true; if (item(T("Logros", "Achievements"), "trophy")) ach_ = true; if (item(T("Opciones", "Settings"), "settings")) set_ = true; if (item(T("Créditos", "Credits"), "users")) cred_ = true; if (item(T("Salir", "Quit"), "log-out")) A.ask(1); u.text(u.W - 24, u.H - 34, strf(T("Versión %s", "Version %s"), sys::version()), 14, rgb(0xffffff, .45f), Fnt::R, Al::R); if (story_) stories();
        if (set_) A.settingsUi(set_); if (load_) loads(); if (cred_) credits(); if (ach_) achievements(); if (guide_) A.guideUi(guide_); if (A.confirm(1, T("¿Salir del juego?", "Quit the game?"), T("Lo que esté en vuelo queda guardado solo.", "Anything in flight is saved automatically."), T("Salir", "Quit"))) { A.saveWorld("autoguardado"); A.quit(); }
    }
    void loads() {
        Ui& u = Ui::get(); u.layer(20); Rect r; if (A.window(r, 720, 620, T("Partidas guardadas", "Saved games"), "folder-open", &load_)) { auto v = A.saves(); v.erase(std::remove_if(v.begin(), v.end(), [](auto& k) { return k.first.rfind("historia", 0) == 0; }), v.end()); if (v.empty()) u.wrap(r, T("Todavía no hay partidas. En vuelo, F5 guarda al instante y el juego guarda solo cada vez que volvés al taller.", "No saves yet. In flight, F5 saves instantly and the game saves by itself whenever you return to the workshop."), 18, th::dim); float off = u.scroll("partidas", r, v.size() * 64.f); for (size_t i = 0; i < v.size(); i++) { u.push((int)i); Rect q{r.x, r.y + i * 64.f - off, r.w - 14, 56}; u.rect(q, u.hover(q) ? th::over : th::box, 5); u.textIn({q.x + 18, q.y + 4, q.w, 28}, v[i].first == "autoguardado" ? T("Guardado automático", "Autosave") : v[i].first == "rapida" ? T("Guardado rápido (F5)", "Quick save (F5)") : v[i].first, 19, th::txt, Fnt::M); u.textIn({q.x + 18, q.y + 28, q.w, 22}, v[i].second, 14, th::faint, Fnt::Mono); if (u.button({q.r() - 132, q.y + 9, 120, 38}, T("Cargar", "Load"), Btn::Main)) { if (A.loadWorld(v[i].first)) { load_ = false; FlightStart s; s.resume = true; bool any = false; for (auto& w : A.world.vessels) if (w && !w->debris) any = true; if (any) A.go(makeFlight(std::move(s))); else A.toast(T("Partida cargada", "Save loaded"), "check", th::ok); } else A.toast(T("No se pudo leer esa partida", "That save could not be read"), "triangle-alert", th::bad); } u.pop(); } u.endScroll(); }
        u.layer(0);
    }
    // ---- historia: tres lugares para guardar ----
    void stories() {
        Ui& u = Ui::get(); Story& S = Story::get(); u.layer(20); Rect r; if (!A.window(r, 860, 640, T("Modo historia", "Story mode"), "book-open", &story_)) { u.layer(0); return; } if (!S.ready()) { u.wrap(r, T("Faltan los archivos de la historia. Volvé a instalar el juego.", "The story files are missing. Please reinstall the game."), 18, th::bad); u.layer(0); return; }
        u.wrap(r.top(50, 10), T("Empezás con una botella y un inflador en el patio de tu abuela. Terminás en Marte, con tu propia empresa.", "You start with a bottle and a bike pump in your grandmother's backyard. You end up on Mars, with your own company."), 17, th::dim, Fnt::R, 1.35f);
        for (int i = 1; i <= 3; i++) {
            u.push(i); Rect b = r.top(146, 12); u.rect(b, th::box, 8); const Json* j = nullptr; std::string nm = "historia" + std::to_string(i); for (auto& k : slots_) if (k.first == nm) j = &k.second; u.textIn({b.x + 20, b.y + 14, 40, 40}, std::to_string(i), 40, rgb(0x46525e), Fnt::CB); Rect q{b.x + 70, b.y + 14, b.w - 90, b.h - 28};
            if (j) {
                int c = clampv((*j)["cap"].i(0), 0, (int)S.chapters.size() - 1); std::string em = (*j)["empresa"].str(), pl = (*j)["jugador"].str(); u.textIn({q.x, q.y, q.w, 30}, em.empty() ? pl : em, 25, th::txt, Fnt::CB); u.textIn({q.x, q.y + 34, q.w, 24}, strf(T("Capítulo %d: %s", "Chapter %d: %s"), c + 1, T(S.chapters[(size_t)c].name).c_str()), 17, th::acc, Fnt::M); u.textIn({q.x, q.y + 60, q.w, 22}, cash((*j)["plata"].num()) + "   ·   " + dayStr((*j)["t"].num()) + "   ·   " + strf(T("%d vuelos", "%d flights"), (*j)["vuelos"].i(0)), 15, th::dim); u.textIn({q.x, q.y + 86, q.w, 20}, strf(T("Guardada el %s", "Saved on %s"), (*j)["fecha"].str().c_str()), 13, th::faint);
                Rect go{q.r() - 170, q.y + 4, 170, 50}; if (u.button(go, T("Continuar", "Continue"), Btn::Main, "play", false, true, 19)) { if (S.resume(nm)) { story_ = false; A.go(makeStory()); } else A.toast(T("No se pudo leer esa historia", "That story could not be read"), "triangle-alert", th::bad); } if (u.button({go.x, go.b() + 12, 170, 36}, T("Borrar", "Delete"), Btn::Ghost, "trash-2", false, true, 15)) { kill_ = i; A.ask(41); }
            } else {
                u.textIn({q.x, q.y, 400, 26}, T("Historia nueva", "New story"), 20, th::txt, Fnt::S); u.textIn({q.x, q.y + 32, 400, 20}, T("¿Cómo te llamás?", "What's your name?"), 15, th::dim); Rect f{q.x, q.y + 58, 360, 46}; if (kill_ == -i || (kill_ >= 0 && i == firstFree())) { u.field(f, who_, T("Tu nombre (o dejalo vacío)", "Your name (or leave it empty)"), 24); const bool en = u.entered; Rect go{q.r() - 170, q.y + 56, 170, 50}; if (u.button(go, T("Empezar", "Start"), Btn::Main, "flag", false, true, 19) || en) { S.start(who_, i); story_ = false; A.go(makeCine(0)); } } else if (u.button(f, T("Usar este lugar", "Use this slot"), Btn::Normal, "plus", false, true, 16)) kill_ = -i;
            } u.pop();
        }
        if (kill_ > 0 && A.confirm(41, T("¿Borrar esta historia?", "Delete this story?"), T("Se pierde todo el avance y no se puede recuperar.", "All progress is lost and cannot be recovered."), T("Borrar", "Delete"))) { std::string p = fs::userDir() + "partidas/historia" + std::to_string(kill_); fs::remove(p + ".json"); fs::remove(p + "-rapida.json"); kill_ = 0; slots_ = S.slots(); } u.layer(0);
    }
    // ---- logros: los mismos con Steam y sin Steam ----
    void achievements() {
        Ui& u = Ui::get(); u.layer(20); Rect r; if (!A.window(r, 1080, 820, T("Logros", "Achievements"), "trophy", &ach_)) { u.layer(0); return; } auto& L = Steam::get().list(); int n = 0; for (auto& a : L) n += a.done; Rect t = r.top(44, 10); u.textIn({t.x, t.y, 300, 30}, strf(T("%d de %d", "%d of %d"), n, (int)L.size()), 24, th::txt, Fnt::CB); Rect bar{t.x + 150, t.y + 11, t.w - 170, 9}; u.rect(bar, th::box, 4); u.rect({bar.x, bar.y, bar.w * (float)n / maxv(1.f, (float)L.size()), bar.h}, th::acc, 4);
        const float h = 84, w = (r.w - 28) / 2; float off = u.scroll("logros", r, (float)((L.size() + 1) / 2) * (h + 8)); for (size_t i = 0; i < L.size(); i++) {
            auto& a = L[i]; Rect q{r.x + (i % 2) * (w + 10), r.y + (float)(i / 2) * (h + 8) - off, w, h}; if (q.b() < r.y || q.y > r.b()) continue; bool secret = a.hidden && !a.done; u.rect(q, a.done ? rgb(0x2b2119) : th::box, 6); if (a.done) u.rect({q.x, q.y + 8, 3, h - 16}, th::acc, 1.5f); Rect ic{q.x + 16, q.y + 18, 48, 48}; u.rect(ic, a.done ? th::acc : rgb(0x2b333c), 8); u.icon(ic.pad(11), secret || a.icon.empty() ? "lock" : a.icon.c_str(), a.done ? rgb(0x1a0d04) : th::faint);
            u.textIn({q.x + 80, q.y + 9, q.w - 92, 24}, secret ? T("Logro secreto", "Secret achievement") : T(a.name), 18.5f, a.done ? th::txt : th::dim, Fnt::S); u.wrap({q.x + 80, q.y + 34, q.w - 92, 40}, secret ? T("Seguí probando cosas.", "Keep trying things.") : T(a.desc), 14, a.done ? th::dim : th::faint, Fnt::R, 1.25f); if (!a.done && a.goal > 0 && !a.stat.empty() && !secret) { float k = (float)clampv(Steam::get().stat(a.stat.c_str()) / a.goal, 0., 1.); u.rect({q.x + 80, q.b() - 9, q.w - 96, 4}, rgb(0x2b333c), 2); u.rect({q.x + 80, q.b() - 9, (q.w - 96) * k, 4}, th::blue, 2); } }
        u.endScroll(); u.layer(0);
    }
    int firstFree() const { for (int i = 1; i <= 3; i++) { bool used = false; for (auto& k : slots_) if (k.first == "historia" + std::to_string(i)) used = true; if (!used) return i; } return 0; }
    void credits() {
        Ui& u = Ui::get(); u.layer(20); Rect r; if (credits_.empty()) { std::string s; if (fs::readText(fs::data(gLang ? "creditos_en.txt" : "creditos.txt"), s)) credits_ = s; else credits_ = T("Juego y motor propios. Física, modelos, sonido y planetas hechos para este proyecto con datos públicos de agencias espaciales.", "Own game and engine. Physics, models, sound and planets made for this project with public data from space agencies."); }
        if (A.window(r, 900, 760, T("Créditos", "Credits"), "users", &cred_)) { float off = u.scroll("cred", r, credH_ + 20); credH_ = u.wrap({r.x, r.y - off, r.w - 20, 0}, credits_, 17, th::dim, Fnt::R, 1.45f); u.endScroll(); } u.layer(0);
    }
};
bool gOpenLibrary = false;
std::unique_ptr<Scene> makeMenu() { return std::make_unique<Menu>(); }

} // namespace ig

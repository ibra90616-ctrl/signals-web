#include "plat/steam.h"
#include "plat/steam_abi.h"
#include "sim/feats.h"
#include <ctime>
#ifdef _WIN32
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#else
#include <dlfcn.h>
#endif
#ifndef IG_STEAM_APPID
#define IG_STEAM_APPID 0      // lo pone herramientas/plataforma.cmake (-DIG_STEAM_APPID=...)
#endif
#ifndef IG_FINAL
#define IG_FINAL 0
#endif

namespace ig {

// ---------- Carga de la biblioteca ----------
struct Steam::Api {
    void* lib = nullptr; int32_t pipe = 0; void *fr = nullptr, *ut = nullptr, *ap = nullptr, *us = nullptr, *ss = nullptr, *ug = nullptr;
#define X(R, N, A) R(*N) A = nullptr;
    IG_STEAM_CORE(X) IG_STEAM_IFACES(X) IG_STEAM_FUNCS(X)
#undef X
};
#define US(F, ...) a_->SteamAPI_ISteamUserStats_##F(a_->us __VA_OPT__(, ) __VA_ARGS__)
#define FR(F, ...) a_->SteamAPI_ISteamFriends_##F(a_->fr __VA_OPT__(, ) __VA_ARGS__)
#define UT(F, ...) a_->SteamAPI_ISteamUtils_##F(a_->ut __VA_OPT__(, ) __VA_ARGS__)
#define AP(F, ...) a_->SteamAPI_ISteamApps_##F(a_->ap __VA_OPT__(, ) __VA_ARGS__)
#define SS(F, ...) a_->SteamAPI_ISteamScreenshots_##F(a_->ss __VA_OPT__(, ) __VA_ARGS__)
#define UG(F, ...) a_->SteamAPI_ISteamUGC_##F(a_->ug __VA_OPT__(, ) __VA_ARGS__)

#ifdef _WIN32
static const char* kLib = "steam_api64.dll";
static void* openLib(const std::string& p) { int n = MultiByteToWideChar(CP_UTF8, 0, p.c_str(), -1, nullptr, 0); std::wstring w((size_t)n, 0); MultiByteToWideChar(CP_UTF8, 0, p.c_str(), -1, w.data(), n); return (void*)LoadLibraryExW(w.c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH); }
static void* symbol(void* l, const char* n) { return (void*)GetProcAddress((HMODULE)l, n); }
static void closeLib(void* l) { FreeLibrary((HMODULE)l); }
static void setVar(const char* k, const std::string& v) { SetEnvironmentVariableA(k, v.c_str()); _putenv_s(k, v.c_str()); }
static std::string nativePath(std::string p) { for (char& c : p) if (c == '/') c = '\\'; return p; }
#else
static const char* kLib = "libsteam_api.so";
static void* openLib(const std::string& p) { return dlopen(p.c_str(), RTLD_NOW | RTLD_LOCAL); }
static void* symbol(void* l, const char* n) { return dlsym(l, n); }
static void closeLib(void* l) { dlclose(l); }
static void setVar(const char* k, const std::string& v) { setenv(k, v.c_str(), 1); }
static std::string nativePath(std::string p) { return p; }
#endif

Steam& Steam::get() { static Steam s; return s; }
// En desarrollo, un archivo steam_appid.txt con el numero (al lado del ejecutable o en la carpeta actual) alcanza para conectarse.
static u32 devApp(const std::string& dir) { if (IG_FINAL) return 0; for (const std::string& p : {dir + "steam_appid.txt", std::string("steam_appid.txt")}) { std::string s; if (fs::exists(p) && fs::readText(p, s)) if (u32 v = (u32)strtoul(s.c_str(), nullptr, 10)) return v; } return 0; }
bool Steam::load(const std::string& dir) {
    if (a_) return true; std::string p = dir + kLib; if (!fs::exists(p)) { why_ = "no esta la biblioteca de Steam"; return false; }
    void* l = openLib(p); if (!l) { why_ = "no se pudo cargar la biblioteca de Steam"; return false; } auto a = std::make_unique<Api>(); a->lib = l; std::string miss, part;
#define X(R, N, A) if (void* f = symbol(l, #N)) memcpy(&a->N, &f, sizeof f); else miss = #N;
    IG_STEAM_CORE(X)
#undef X
    if (!miss.empty()) { why_ = "biblioteca de Steam incompleta: " + miss; closeLib(l); return false; }
#define X(R, N, A) if (void* f = symbol(l, #N)) memcpy(&a->N, &f, sizeof f); else part += std::string(" ") + #N;
    IG_STEAM_IFACES(X) IG_STEAM_FUNCS(X)
#undef X
    // Con una biblioteca de otra version puede faltar alguna parte: esa parte se apaga y el resto anda.
    struct { const char* key; void* (**get)(); } grp[] = {{"SteamFriends", &a->SteamAPI_SteamFriends_v018}, {"SteamUtils", &a->SteamAPI_SteamUtils_v010}, {"SteamApps", &a->SteamAPI_SteamApps_v009}, {"SteamUserStats", &a->SteamAPI_SteamUserStats_v013}, {"SteamScreenshots", &a->SteamAPI_SteamScreenshots_v003}, {"SteamUGC", &a->SteamAPI_SteamUGC_v021}};
    if (!part.empty()) { LOGW("Steam: la biblioteca es de otra version, falta:%s", part.c_str()); for (auto& g : grp) if (part.find(std::string("I") + g.key + "_") != std::string::npos) *g.get = nullptr; }
    a_ = a.release(); return true;
}
bool Steam::restartIfNeeded(const std::string& dir) { return IG_STEAM_APPID != 0 && !devApp(dir) && load(dir) && a_->SteamAPI_RestartAppIfNecessary(IG_STEAM_APPID); }

bool Steam::init(const std::string& dir) {
    final_ = IG_FINAL; loadList(); { Feats& F = Feats::get(); F.unlock = [](const char* i) { Steam::get().unlock(i); }; F.add = [](const char* i, double v) { Steam::get().add(i, v); }; F.best = [](const char* i, double v) { Steam::get().best(i, v); }; F.open(fs::userDir() + "hazanas.json"); }   // con o sin Steam
    fs::makeDirs(workshopDir()); app_ = devApp(dir); if (app_) { setVar("SteamAppId", strf("%u", app_)); setVar("SteamGameId", strf("%u", app_)); } else app_ = IG_STEAM_APPID;
    if (!app_) { why_ = "version sin Steam"; LOGI("Steam: no (%s)", why_.c_str()); return false; } if (!load(dir)) { LOGI("Steam: no (%s)", why_.c_str()); return false; }
    char err[1024] = {}; int r = a_->SteamAPI_InitFlat(&err); err[1023] = 0; if (r) { why_ = r == 2 ? "Steam no esta abierto" : r == 3 ? "el programa de Steam es viejo" : "Steam no acepto la conexion"; LOGI("Steam: no (%s) %s", why_.c_str(), err); return false; }
    a_->SteamAPI_ManualDispatch_Init(); a_->pipe = a_->SteamAPI_GetHSteamPipe(); auto I = [](void* (*f)()) { return f ? f() : nullptr; };
    a_->fr = I(a_->SteamAPI_SteamFriends_v018); a_->ut = I(a_->SteamAPI_SteamUtils_v010); a_->ap = I(a_->SteamAPI_SteamApps_v009); a_->us = I(a_->SteamAPI_SteamUserStats_v013); a_->ss = I(a_->SteamAPI_SteamScreenshots_v003); a_->ug = I(a_->SteamAPI_SteamUGC_v021);
    on_ = true; why_.clear(); std::string l; if (a_->ap) { const char* q = AP(GetCurrentGameLanguage); l = q ? q : ""; if (!l.empty()) lang_ = l == "spanish" || l == "latam" ? 0 : 1; } if (a_->ut) { deck_ = UT(IsSteamRunningOnSteamDeck); app_ = UT(GetAppID); }
    if (a_->ss) SS(HookScreenshots, true); pull(); refreshItems(); LOGI("Steam: conectado, aplicacion %u, compilacion %d, idioma %s%s", app_, a_->ap ? AP(GetAppBuildId) : 0, l.c_str(), deck_ ? ", Steam Deck" : ""); return true;
}
void Steam::shutdown() {
    Feats::get().close(); if (dirty_) saveLocal(); if (!on_) return; if (store_) store(); if (a_->fr) FR(ClearRichPresence); if (kb_ && a_->ut) UT(DismissFloatingGamepadTextInput); on_ = false; a_->SteamAPI_Shutdown();   // la biblioteca queda cargada a proposito: puede tener hilos propios
}
void Steam::update() {
    double t = nowSeconds(); if (dirty_ && t - tLocal_ > 20) saveLocal(); if (!on_) return; pump(); if (!on_) return;
    if (a_->fr && rich_ != richSent_ && t - tRich_ > 2) { tRich_ = t; for (auto& q : richSent_) if (!rich_.count(q.first)) FR(SetRichPresence, q.first.c_str(), ""); for (auto& q : rich_) { auto it = richSent_.find(q.first); if (it == richSent_.end() || it->second != q.second) FR(SetRichPresence, q.first.c_str(), q.second.c_str()); } richSent_ = rich_; }
    if (store_ && (now_ || t - tStore_ > 60)) store();
    if (sh_.step == Share::Send && upd_ && a_->ug) { uint64_t d = 0, n = 0; int s = UG(GetItemUpdateProgress, upd_, &d, &n); sh_.k = clampv((float)(s > 0 ? (s - 1) / 5. : 0) + (n ? .2f * (float)((double)d / (double)n) : 0.f), sh_.k, .99f); }
}

// ---------- Avisos de Steam ----------
template <class T> static T rd(const u8* d, int n) { T t{}; if (d && n > 0) memcpy((void*)&t, d, (size_t)minv((int)sizeof t, n)); return t; }
void Steam::pump() {
    a_->SteamAPI_ManualDispatch_RunFrame(a_->pipe); sw::Msg m{}; for (int k = 0; k < 256 && on_ && a_->SteamAPI_ManualDispatch_GetNextCallback(a_->pipe, &m); k++) {
        if (m.id == sw::CallDone::ID) {
            auto c = rd<sw::CallDone>(m.data, m.size); if (calls_.erase(c.call) && c.size <= 65536) { std::vector<u8> b(c.size + 8); bool bad = false; if (a_->SteamAPI_ManualDispatch_GetAPICallResult(a_->pipe, c.call, b.data(), (int)c.size, c.cb, &bad)) result(c.cb, b.data(), (int)c.size, bad); else result(c.cb, b.data(), 0, true); }
        } else handle(m.id, m.data, m.size);
        a_->SteamAPI_ManualDispatch_FreeLastCallback(a_->pipe);
        if (m.id == sw::Closing::ID) { LOGI("Steam se cierra: el juego sigue sin conexion"); if (store_) store(); on_ = false; why_ = "Steam se cerro"; a_->SteamAPI_Shutdown(); }
    }
}
void Steam::handle(int id, const u8* d, int n) {
    if (id == sw::Overlay::ID) { overlay_ = rd<sw::Overlay>(d, n).active != 0; if (overlay_) pause_ = true; }
    else if (id == sw::ShotAsked::ID) { if (nowSeconds() - tShot_ > 1.5) shotAsk_ = true; }
    else if (id == sw::FloatTextDone::ID) kb_ = false;
    else if (id == sw::StatsStored::ID) { auto r = rd<sw::StatsStored>(d, n); if ((u32)(r.game & 0xffffff) == (app_ & 0xffffff) && r.result != sw::OK) { LOGW("Steam no guardo las estadisticas (%d)", r.result); if (r.result != 8) { for (auto& s : st_) s.sent = -1; store_ = true; now_ = false; tStore_ = nowSeconds(); } } }   // 8: valor fuera de los limites puestos en Steamworks; repetirlo no sirve
    else if (id == sw::ItemHere::ID) { if (rd<sw::ItemHere>(d, n).app == app_) refreshItems(); }
    else if (id == sw::ItemDown::ID) { auto r = rd<sw::ItemDown>(d, n); if (r.app == app_) { if (r.result != sw::OK) LOGW("Workshop: no se pudo bajar %llu (%d)", (unsigned long long)r.item, r.result); else refreshItems(); } }
    else if (id == sw::SubsChanged::ID) refreshItems();
}

// ---------- Logros y estadisticas ----------
void Steam::loadList() {
    if (!ach_.empty()) return; std::string s, e; Json j; if (!fs::readText(fs::data("logros.json"), s) || !Json::parse(s, j, &e)) { LOGE("logros.json: %s", e.empty() ? "no esta" : e.c_str()); return; }
    for (auto& o : j["estadisticas"].arr()) { Stat q; q.id = o["id"].str(); q.name[0] = o["n"][(size_t)0].str(); q.name[1] = o["n"][1].str(); q.best = o["tipo"].str() == "mayor"; q.whole = o["entero"].b(true); si_[q.id] = (int)st_.size(); st_.push_back(q); }
    for (auto& o : j["logros"].arr()) { Ach a; a.id = o["id"].str(); a.name[0] = o["n"][(size_t)0].str(); a.name[1] = o["n"][1].str(); a.desc[0] = o["d"][(size_t)0].str(); a.desc[1] = o["d"][1].str(); a.when = o["cuando"].str(); a.icon = o["icono"].str("trophy"); a.hidden = o["oculto"].b(); a.stat = o["estadistica"].str(); a.goal = o["meta"].num(); ai_[a.id] = (int)ach_.size(); ach_.push_back(a); }
    Json k; if (fs::exists(fs::userDir() + "logros.json") && fs::readText(fs::userDir() + "logros.json", s) && Json::parse(s, k)) { for (auto& q : k["logros"].items()) if (auto it = ai_.find(q.first); it != ai_.end()) { ach_[(size_t)it->second].done = true; ach_[(size_t)it->second].date = q.second.num(); } for (auto& q : k["estadisticas"].items()) if (auto it = si_.find(q.first); it != si_.end()) st_[(size_t)it->second].v = q.second.num(); }
}
void Steam::saveLocal() {
    Json a = Json::object(), s = Json::object(), j = Json::object(); for (auto& q : ach_) if (q.done) a.set(q.id, q.date); for (auto& q : st_) if (q.v != 0) s.set(q.id, q.v); j.set("logros", a); j.set("estadisticas", s); std::string t = j.dump(1); fs::writeAtomic(fs::userDir() + "logros.json", t.data(), t.size()); dirty_ = false; tLocal_ = nowSeconds();
}
// Junta lo guardado aca con lo que tiene Steam: gana el que avanzo mas.
void Steam::pull() {
    if (!a_->us) return; int miss = 0; for (auto& a : ach_) { bool d = false; if (!US(GetAchievement, a.id.c_str(), &d)) { miss++; continue; } if (d && !a.done) { a.done = true; a.date = (double)time(nullptr); dirty_ = true; } else if (a.done && !d) { US(SetAchievement, a.id.c_str()); store_ = now_ = true; } }
    if (miss) LOGW("Steam: %d logros de datos/logros.json todavia no estan publicados en Steamworks", miss);
    for (auto& s : st_) { double v = 0; bool ok; if (s.whole) { int32_t i = 0; ok = US(GetStatInt32, s.id.c_str(), &i); v = i; } else { float f = 0; ok = US(GetStatFloat, s.id.c_str(), &f); v = f; } if (!ok) continue; s.sent = v; if (v > s.v) { s.v = v; dirty_ = true; } else if (s.v > v * (1 + 1e-6)) store_ = true; } for (auto& s : st_) check(s);
}
void Steam::store() {
    if (!a_->us) { store_ = now_ = false; return; } for (auto& s : st_) if (s.v != s.sent) { bool ok = s.whole ? US(SetStatInt32, s.id.c_str(), (int32_t)minv(s.v, 2147483000.)) : US(SetStatFloat, s.id.c_str(), (float)s.v); if (ok) s.sent = s.v; }
    US(StoreStats); store_ = now_ = false; tStore_ = nowSeconds();
}
bool Steam::unlock(const char* id) {
    auto it = ai_.find(id); if (it == ai_.end()) { LOGW("logro desconocido: %s", id); return false; } Ach& a = ach_[(size_t)it->second]; if (a.done) return false; a.done = true; a.date = (double)time(nullptr); LOGI("logro: %s", id);
    if (on_ && a_->us) { US(SetAchievement, id); store_ = now_ = true; } saveLocal(); if (onUnlock) onUnlock(a, on_ && a_->ut && UT(IsOverlayEnabled)); return true;
}
bool Steam::done(const char* id) const { auto it = ai_.find(id); return it != ai_.end() && ach_[(size_t)it->second].done; }
double Steam::stat(const char* id) const { auto it = si_.find(id); return it == si_.end() ? 0 : st_[(size_t)it->second].v; }
void Steam::check(const Stat& s) { for (size_t i = 0; i < ach_.size(); i++) if (!ach_[i].done && ach_[i].goal > 0 && ach_[i].stat == s.id && s.v >= ach_[i].goal) unlock(ach_[i].id.c_str()); }
void Steam::add(const char* id, double v) {
    auto it = si_.find(id); if (it == si_.end() || !(v > 0)) return; Stat& s = st_[(size_t)it->second]; double o = s.v; s.v += v; dirty_ = store_ = true; check(s);
    if (on_ && a_->us && s.whole) for (auto& a : ach_) if (!a.done && a.goal >= 10 && a.stat == s.id) for (double k : {.25, .5, .75}) if (o < a.goal * k && s.v >= a.goal * k) US(IndicateAchievementProgress, a.id.c_str(), (uint32_t)s.v, (uint32_t)a.goal);   // aviso "25 de 100"
}
void Steam::best(const char* id, double v) { auto it = si_.find(id); if (it == si_.end()) return; Stat& s = st_[(size_t)it->second]; if (s.whole) v = std::floor(v); if (!(v > s.v) || !std::isfinite(v)) return; s.v = v; dirty_ = store_ = true; check(s); }
void Steam::resetAll() { if (final_) return; for (auto& a : ach_) { a.done = false; a.date = 0; } for (auto& s : st_) s.v = 0, s.sent = -1; if (on_ && a_->us) { US(ResetAllStats, true); US(StoreStats); } saveLocal(); }

// ---------- Presencia, superposicion, teclado y capturas ----------
void Steam::presence(const char* token, const std::vector<std::pair<std::string, std::string>>& vars, const std::string& plain) {
    if (!on_) return; std::map<std::string, std::string> m; if (token && *token) m["steam_display"] = std::string("#") + token; for (auto& q : vars) m[q.first] = q.second; if (!plain.empty()) m["status"] = plain; for (auto& q : m) if (q.second.size() > 255) { size_t n = 255; while (n && ((u8)q.second[n] & 0xC0) == 0x80) n--; q.second.resize(n); } rich_ = std::move(m);
}
bool Steam::bigPicture() const { return on_ && a_->ut && UT(IsSteamInBigPictureMode); }
void Steam::openAchievements() { if (on_ && a_->fr) FR(ActivateGameOverlay, "achievements"); }
void Steam::openWeb(const std::string& u) { if (on_ && a_->fr && a_->ut && UT(IsOverlayEnabled)) FR(ActivateGameOverlayToWebPage, u.c_str(), 0); else if (openUrl) openUrl(u.c_str()); }
void Steam::textField(bool act, int x, int y, int w, int h, bool number) {
    if (act == field_) return; field_ = act; if (!on_ || !a_->ut) return; if (act) { if (deck_ || bigPicture()) kb_ = UT(ShowFloatingGamepadTextInput, number ? 3 : 0, x, y, w, h); } else if (kb_) { UT(DismissFloatingGamepadTextInput); kb_ = false; }
}
void Steam::addShot(const std::string& f, int w, int h, const std::string& place) {
    tShot_ = nowSeconds(); shotAsk_ = false; if (!on_ || !a_->ss || f == shotPath_) return; shotPath_ = f; uint32_t s = SS(AddScreenshotToLibrary, f.c_str(), nullptr, w, h); if (!s) { LOGW("Steam no acepto la captura"); return; } if (!place.empty()) SS(SetLocation, s, place.c_str());
}

// ---------- Workshop ----------
static const char* kFile = "cohete.json"; static const char* kPhoto = "foto.jpg"; static std::string ids(u64 v) { return strf("%llu", (unsigned long long)v); }
bool Steam::craftOk(const std::string& s, std::string* why) {   // primero el tamano y la profundidad (sin eso no se puede leer tranquilo), despues la forma
    auto no = [&](const char* m) { if (why) *why = m; return false; }; if (s.size() > 4u << 20) return no("archivo demasiado grande"); int d = 0; bool q = false; for (size_t i = 0; i < s.size(); i++) { char c = s[i]; if (q) { if (c == '\\') i++; else if (c == '"') q = false; } else if (c == '"') q = true; else if (c == '[' || c == '{') { if (++d > 24) return no("demasiados niveles"); } else if (c == ']' || c == '}') d--; }
    Json j; std::string e; if (!Json::parse(s, j, &e) || !j.isObj()) return no("no es un cohete"); const Json& p = j["piezas"]; if (!p.isArr() || p.size() < 1) return no("no tiene piezas"); if (p.size() > 5000) return no("demasiadas piezas"); for (auto& o : p.arr()) if (!o.isObj()) return no("pieza rota"); return true;
}
static Json readShared() { std::string s; Json j; if (fs::exists(Steam::workshopDir() + "compartidos.json") && fs::readText(Steam::workshopDir() + "compartidos.json", s) && Json::parse(s, j) && j.isObj()) return j; return Json::object(); }
bool Steam::share(const std::string& name, const std::string& desc, const std::string& json, const std::string& photo, const std::vector<std::string>& tags) {
    if (!on_ || !a_->ug || sh_.step == Share::Create || sh_.step == Share::Send) return false; std::string dir = workshopDir() + "subida/", e; std::vector<u8> ph; sh_ = {}; sh_.name = name; upd_ = 0; fresh_ = false;
    auto bad = [&](const char* es, const char* en) { sh_.step = Share::Failed; sh_.err[0] = es; sh_.err[1] = en; LOGW("Workshop: %s", es); return false; };
    if (!craftOk(json, &e)) return bad("El cohete no se puede compartir: está vacío o dañado.", "This rocket cannot be shared: it is empty or damaged."); if (!fs::read(photo, ph) || ph.empty()) return bad("Falta la foto del cohete.", "The rocket's picture is missing."); if (ph.size() >= 1000000) return bad("La foto pesa más de 1 MB.", "The picture is larger than 1 MB.");
    fs::makeDirs(dir); if (!fs::writeAtomic(dir + kFile, json.data(), json.size()) || !fs::writeAtomic(dir + kPhoto, ph.data(), ph.size())) return bad("No se pudo preparar la carpeta para subir.", "Could not prepare the upload folder.");
    shDesc_ = desc; shTags_ = tags; Json j; Json::parse(json, j); Json m = Json::object(); m.set("version", 1); m.set("piezas", (int)j["piezas"].size()); shMeta_ = m.dump(0); sh_.item = strtoull(readShared()[name.c_str()].str().c_str(), nullptr, 10);
    if (sh_.item) send(); else { sh_.step = Share::Create; fresh_ = true; u64 c = UG(CreateItem, app_, 0); if (c) calls_[c] = 1; else shareFail(2); } return sh_.step != Share::Failed;
}
void Steam::send() {
    std::string dir = nativePath(workshopDir() + "subida"), photo = nativePath(workshopDir() + "subida/" + kPhoto); sh_.step = Share::Send; upd_ = UG(StartItemUpdate, app_, sh_.item); std::string t = sh_.name; if (t.size() > 128) { size_t n = 128; while (n && ((u8)t[n] & 0xC0) == 0x80) n--; t.resize(n); } std::vector<const char*> v; for (auto& s : shTags_) v.push_back(s.c_str()); sw::Strings g{v.data(), (int32_t)v.size()};
    bool ok = UG(SetItemTitle, upd_, t.c_str()) && UG(SetItemDescription, upd_, shDesc_.substr(0, 7900).c_str()) && UG(SetItemMetadata, upd_, shMeta_.c_str()) && UG(SetItemContent, upd_, dir.c_str()) && UG(SetItemPreview, upd_, photo.c_str()) && (v.empty() || UG(SetItemTags, upd_, &g, false)); if (ok && fresh_) ok = UG(SetItemVisibility, upd_, 0);
    u64 c = ok ? UG(SubmitItemUpdate, upd_, "") : 0; if (c) calls_[c] = 1; else shareFail(8);
}
void Steam::shareFail(int r) {
    if (r == 9 && !fresh_ && sh_.item) { fresh_ = true; sh_.item = 0; sh_.step = Share::Create; u64 c = UG(CreateItem, app_, 0); if (c) { calls_[c] = 1; return; } }   // lo habia borrado de su Workshop: se crea de nuevo
    static const struct { int r; const char *es, *en; } E[] = {{3, "No hay conexión con Steam.", "No connection to Steam."}, {15, "Steam no dio permiso para subirlo.", "Steam denied the upload."}, {16, "Steam tardó demasiado en contestar. Probá de nuevo.", "Steam took too long to answer. Try again."}, {17, "Tu cuenta de Steam tiene bloqueado el Workshop.", "Your Steam account is blocked from the Workshop."}, {20, "El Workshop no está disponible ahora. Probá más tarde.", "The Workshop is unavailable right now. Try again later."}, {21, "No hay una sesión de Steam abierta.", "You are not signed in to Steam."}, {24, "Tu cuenta de Steam todavía no puede publicar en el Workshop.", "Your Steam account cannot publish to the Workshop yet."}, {25, "La foto es demasiado grande o no te queda lugar en Steam Cloud.", "The picture is too large or your Steam Cloud is full."}};
    sh_.step = Share::Failed; sh_.err[0] = strf("Steam no pudo subir el cohete (código %d).", r); sh_.err[1] = strf("Steam could not upload the rocket (code %d).", r); for (auto& q : E) if (q.r == r) sh_.err[0] = q.es, sh_.err[1] = q.en; LOGW("Workshop: fallo al compartir (%d)", r); upd_ = 0;
    if (fresh_ && sh_.item) { UG(DeleteItem, sh_.item); sh_.item = 0; }   // no dejar un articulo vacio
}
void Steam::result(int id, const u8* d, int n, bool failed) {
    if (id == sw::ItemMade::ID && sh_.step == Share::Create) { auto r = rd<sw::ItemMade>(d, n); if (failed || r.result != sw::OK) { shareFail(failed ? 3 : r.result); return; } sh_.item = r.item; sh_.legal = r.legal; send(); }
    else if (id == sw::ItemSent::ID && sh_.step == Share::Send) {
        auto r = rd<sw::ItemSent>(d, n); if (failed || r.result != sw::OK) { shareFail(failed ? 3 : r.result); return; } sh_.legal = r.legal; sh_.step = Share::Done; sh_.k = 1; upd_ = 0; Json j = readShared(); j.set(sh_.name, ids(sh_.item)); std::string s = j.dump(1); fs::writeAtomic(workshopDir() + "compartidos.json", s.data(), s.size()); LOGI("Workshop: compartido %s", ids(sh_.item).c_str());
    }
}
void Steam::refreshItems() {
    if (!a_->ug) return; uint32_t n = minv<uint32_t>(UG(GetNumSubscribedItems, false), 2000); std::vector<u64> v(n); n = n ? UG(GetSubscribedItems, (sw::Item*)v.data(), n, false) : 0; v.resize(n); bool ch = false; std::string dir = workshopDir();
    for (u64 it : v) {
        uint32_t s = UG(GetItemState, it); if (!(s & sw::INSTALLED) || (s & sw::NEEDS_UPDATE)) { if (!(s & (sw::DOWNLOADING | sw::PENDING))) UG(DownloadItem, it, false); if (!(s & sw::INSTALLED)) continue; }
        uint64_t size = 0; uint32_t when = 0; char f[2048] = {}; if (!UG(GetItemInstallInfo, it, &size, f, sizeof f, &when)) continue; f[2047] = 0; std::string to = dir + ids(it), txt, old, e; std::vector<u8> ph; if (size > 16u << 20 || !fs::readText(std::string(f) + "/" + kFile, txt) || !craftOk(txt, &e)) { LOGW("Workshop: %s descartado (%s)", ids(it).c_str(), e.empty() ? "no trae un cohete" : e.c_str()); continue; }
        if (fs::exists(to + ".json") && fs::readText(to + ".json", old) && old == txt) continue; fs::writeAtomic(to + ".json", txt.data(), txt.size()); if (fs::exists(std::string(f) + "/" + kPhoto) && fs::read(std::string(f) + "/" + kPhoto, ph) && ph.size() < 1500000) fs::writeAtomic(to + ".jpg", ph.data(), ph.size()); ch = true;
    }
    for (auto& p : fs::list(dir, ".json")) { u64 it = strtoull(p.c_str(), nullptr, 10); if (it && ids(it) + ".json" == p && std::find(v.begin(), v.end(), it) == v.end()) { fs::remove(dir + p); fs::remove(dir + ids(it) + ".jpg"); ch = true; } } if (ch) itemsV_++;
}
void Steam::openItem(u64 id) { openWeb("https://steamcommunity.com/sharedfiles/filedetails/?id=" + ids(id)); }
void Steam::openWorkshop() { if (app_) openWeb(strf("https://steamcommunity.com/app/%u/workshop/", app_)); }
void Steam::unsubscribe(u64 id) { if (on_ && a_->ug) UG(UnsubscribeItem, id); }

} // namespace ig

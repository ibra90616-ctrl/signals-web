// Biblioteca de Steam de mentira, solo para probar src/plat/steam.cpp sin Steam: cuenta las llamadas, guarda lo ultimo que recibio y
// encola avisos. No tiene nada de Valve ni se entrega con el juego. La maneja tests/steam/prueba.cpp con las funciones falsa_*.
#include "plat/steam_abi.h"
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <deque>
#include <map>
#include <string>
#include <vector>
#ifdef _WIN32
#define EXP extern "C" __declspec(dllexport)
#else
#define EXP extern "C" __attribute__((visibility("default")))
#endif
using namespace ig; using std::string;
static std::map<string, int> N; static std::map<string, string> K; struct Q { int id; std::vector<uint8_t> d; sw::Call call = 0; bool failed = false; }; static std::deque<Q> q; static bool held = false, manual = false, inited = false; static Q cur; static std::map<sw::Call, Q> R; static sw::Call nextCall = 1000; static int32_t iface[6]; static string buf;
static void hit(const char* f, bool needInit = true) { N[f]++; if (needInit && !inited) N["ERROR sin iniciar"]++; }
template <class T> static void push(const T& t) { Q a; a.id = T::ID; a.d.assign((const uint8_t*)&t, (const uint8_t*)&t + sizeof t); q.push_back(a); }
template <class T> static sw::Call later(const T& t, bool failed = false) { Q a; a.id = T::ID; a.d.assign((const uint8_t*)&t, (const uint8_t*)&t + sizeof t); a.call = ++nextCall; a.failed = failed; R[a.call] = a; sw::CallDone c{a.call, T::ID, (uint32_t)sizeof t}; push(c); return a.call; }
static int num(const string& k, int d = 0) { auto i = K.find(k); return i == K.end() || i->second.empty() ? d : atoi(i->second.c_str()); }
// ---- Manejo desde la prueba ----
EXP int falsa_cuenta(const char* f) { auto i = N.find(f); return i == N.end() ? 0 : i->second; }
EXP void falsa_poner(const char* k, const char* v) { K[k] = v; }
EXP const char* falsa_leer(const char* k) { auto i = K.find(k); return i == K.end() ? "" : i->second.c_str(); }
EXP void falsa_aviso(int id, const void* d, int n) { Q a; a.id = id; if (n) a.d.assign((const uint8_t*)d, (const uint8_t*)d + n); q.push_back(a); }
EXP int falsa_total() { int t = 0; for (auto& a : N) if (a.first.rfind("Steam", 0) == 0) t += a.second; return t; }
// Con FALSA_SALIDA=archivo, al cerrar escribe todo lo que recibio: sirve para probar el juego entero, no solo prueba.cpp.
static struct Fin { ~Fin() { const char* f = getenv("FALSA_SALIDA"); FILE* o = f ? fopen(f, "w") : nullptr; if (!o) return; for (auto& a : N) fprintf(o, "%6d  %s\n", a.second, a.first.c_str()); for (auto& a : K) fprintf(o, "%s = %s\n", a.first.c_str(), a.second.c_str()); fclose(o); } } fin;
// ---- Nucleo ----
EXP int SteamAPI_InitFlat(char (*e)[1024]) { hit(__func__, false); int r = num("init"); if (r) { strcpy(*e, "falla pedida"); return r; } inited = true; return 0; }
EXP void SteamAPI_Shutdown() { hit(__func__); inited = false; }
EXP bool SteamAPI_RestartAppIfNecessary(uint32_t a) { hit(__func__, false); K["reinicio app"] = std::to_string(a); return num("reinicio") != 0; }
EXP int32_t SteamAPI_GetHSteamPipe() { hit(__func__); return 7; }
EXP void SteamAPI_ManualDispatch_Init() { hit(__func__); manual = true; }
EXP void SteamAPI_ManualDispatch_RunFrame(int32_t p) { hit(__func__); if (p != 7 || !manual) N["ERROR canal"]++; }
EXP bool SteamAPI_ManualDispatch_GetNextCallback(int32_t p, sw::Msg* m) { hit(__func__); if (p != 7 || !manual) N["ERROR canal"]++; if (held) N["ERROR aviso sin liberar"]++; if (q.empty()) return false; cur = q.front(); q.pop_front(); held = true; m->user = 1; m->id = cur.id; m->data = cur.d.data(); m->size = (int32_t)cur.d.size(); return true; }
EXP void SteamAPI_ManualDispatch_FreeLastCallback(int32_t) { hit(__func__); if (!held) N["ERROR liberar de mas"]++; held = false; cur = {}; }
EXP bool SteamAPI_ManualDispatch_GetAPICallResult(int32_t, sw::Call c, void* b, int n, int id, bool* f) { hit(__func__); auto i = R.find(c); if (i == R.end() || i->second.id != id || (int)i->second.d.size() != n) { N["ERROR resultado"]++; return false; } memcpy(b, i->second.d.data(), (size_t)n); *f = i->second.failed; R.erase(i); return true; }
// ---- Interfaces ----
EXP void* SteamAPI_SteamFriends_v018() { hit(__func__); return &iface[0]; }
EXP void* SteamAPI_SteamUtils_v010() { hit(__func__); return &iface[1]; }
EXP void* SteamAPI_SteamApps_v009() { hit(__func__); return &iface[2]; }
EXP void* SteamAPI_SteamUserStats_v013() { hit(__func__); return &iface[3]; }
EXP void* SteamAPI_SteamScreenshots_v003() { hit(__func__); return &iface[4]; }
static void is(void* s, int k) { if (s != &iface[k]) N["ERROR interfaz"]++; }
// ---- Logros y estadisticas ----
EXP bool SteamAPI_ISteamUserStats_GetStatInt32(void* s, const char* k, int32_t* v) { hit(__func__); is(s, 3); *v = num(string("stat:") + k); return true; }
EXP bool SteamAPI_ISteamUserStats_GetStatFloat(void* s, const char* k, float* v) { hit(__func__); is(s, 3); *v = (float)atof(K[string("stat:") + k].c_str()); return true; }
EXP bool SteamAPI_ISteamUserStats_SetStatInt32(void* s, const char* k, int32_t v) { hit(__func__); is(s, 3); K[string("stat:") + k] = std::to_string(v); return true; }
EXP bool SteamAPI_ISteamUserStats_SetStatFloat(void* s, const char* k, float v) { hit(__func__); is(s, 3); K[string("stat:") + k] = std::to_string(v); return true; }
EXP bool SteamAPI_ISteamUserStats_GetAchievement(void* s, const char* k, bool* v) { hit(__func__); is(s, 3); if (K["sin publicar"] == k) return false; *v = num(string("logro:") + k) != 0; return true; }
EXP bool SteamAPI_ISteamUserStats_SetAchievement(void* s, const char* k) { hit(__func__); is(s, 3); K[string("logro:") + k] = "1"; K["ultimo logro"] = k; return true; }
EXP bool SteamAPI_ISteamUserStats_ResetAllStats(void* s, bool) { hit(__func__); is(s, 3); return true; }
EXP bool SteamAPI_ISteamUserStats_StoreStats(void* s) { hit(__func__); is(s, 3); sw::StatsStored r{(uint64_t)num("app", 1234560), num("guardar", 1)}; push(r); return true; }
EXP bool SteamAPI_ISteamUserStats_IndicateAchievementProgress(void* s, const char* k, uint32_t a, uint32_t b) { hit(__func__); is(s, 3); K["progreso"] = string(k) + " " + std::to_string(a) + "/" + std::to_string(b); return true; }
// ---- Presencia, cliente, teclado ----
EXP bool SteamAPI_ISteamFriends_SetRichPresence(void* s, const char* k, const char* v) { hit(__func__); is(s, 0); K[string("rica:") + k] = v; return true; }
EXP void SteamAPI_ISteamFriends_ClearRichPresence(void* s) { hit(__func__); is(s, 0); }
EXP const char* SteamAPI_ISteamFriends_GetPersonaName(void* s) { hit(__func__); is(s, 0); return "Alguien"; }
EXP void SteamAPI_ISteamFriends_ActivateGameOverlay(void* s, const char* d) { hit(__func__); is(s, 0); K["superposicion"] = d; }
EXP void SteamAPI_ISteamFriends_ActivateGameOverlayToWebPage(void* s, const char* u, int) { hit(__func__); is(s, 0); K["web"] = u; }
EXP bool SteamAPI_ISteamUtils_IsOverlayEnabled(void* s) { hit(__func__); is(s, 1); return num("con superposicion", 1) != 0; }
EXP bool SteamAPI_ISteamUtils_IsSteamRunningOnSteamDeck(void* s) { hit(__func__); is(s, 1); return num("mazo") != 0; }
EXP bool SteamAPI_ISteamUtils_IsSteamInBigPictureMode(void* s) { hit(__func__); is(s, 1); return num("pantalla grande") != 0; }
EXP uint32_t SteamAPI_ISteamUtils_GetAppID(void* s) { hit(__func__); is(s, 1); return (uint32_t)num("app", 1234560); }
EXP bool SteamAPI_ISteamUtils_ShowFloatingGamepadTextInput(void* s, int m, int x, int y, int w, int h) { hit(__func__); is(s, 1); K["teclado"] = std::to_string(m) + " " + std::to_string(x) + " " + std::to_string(y) + " " + std::to_string(w) + " " + std::to_string(h); return true; }
EXP bool SteamAPI_ISteamUtils_DismissFloatingGamepadTextInput(void* s) { hit(__func__); is(s, 1); return true; }
EXP const char* SteamAPI_ISteamApps_GetCurrentGameLanguage(void* s) { hit(__func__); is(s, 2); buf = K.count("idioma") ? K["idioma"] : "latam"; return buf.c_str(); }
EXP int SteamAPI_ISteamApps_GetAppBuildId(void* s) { hit(__func__); is(s, 2); return 42; }
// ---- Capturas ----
EXP uint32_t SteamAPI_ISteamScreenshots_WriteScreenshot(void* s, void*, uint32_t, int, int) { hit(__func__); is(s, 4); return 5; }
EXP uint32_t SteamAPI_ISteamScreenshots_AddScreenshotToLibrary(void* s, const char* f, const char*, int w, int h) { hit(__func__); is(s, 4); K["captura"] = string(f) + " " + std::to_string(w) + "x" + std::to_string(h); return 5; }
EXP void SteamAPI_ISteamScreenshots_HookScreenshots(void* s, bool b) { hit(__func__); is(s, 4); K["capturas propias"] = b ? "1" : "0"; }
EXP bool SteamAPI_ISteamScreenshots_SetLocation(void* s, uint32_t, const char* l) { hit(__func__); is(s, 4); K["lugar"] = l; return true; }
#ifndef FALSA_SIN_WORKSHOP      // con FALSA_SIN_WORKSHOP imita una biblioteca de otra version, sin esta parte
EXP void* SteamAPI_SteamUGC_v021() { hit(__func__); return &iface[5]; }
EXP sw::Call SteamAPI_ISteamUGC_CreateItem(void* s, uint32_t a, int t) { hit(__func__); is(s, 5); if ((int)a != num("app", 1234560) || t) N["ERROR crear"]++; sw::ItemMade r{num("crear", 1), 7700000001ull, num("acuerdo") != 0}; return later(r, num("crear cortado") != 0); }
EXP sw::Call SteamAPI_ISteamUGC_DeleteItem(void* s, sw::Item) { hit(__func__); is(s, 5); return 0; }
EXP sw::Upd SteamAPI_ISteamUGC_StartItemUpdate(void* s, uint32_t, sw::Item i) { hit(__func__); is(s, 5); K["actualiza"] = std::to_string(i); return 99; }
#define SET(F, k) EXP bool SteamAPI_ISteamUGC_##F(void* s, sw::Upd u, const char* v) { hit(__func__); is(s, 5); if (u != 99) N["ERROR actualizacion"]++; K[k] = v; return true; }
SET(SetItemTitle, "titulo") SET(SetItemDescription, "descripcion") SET(SetItemMetadata, "datos") SET(SetItemContent, "contenido") SET(SetItemPreview, "foto")
EXP bool SteamAPI_ISteamUGC_SetItemVisibility(void* s, sw::Upd, int v) { hit(__func__); is(s, 5); K["visible"] = std::to_string(v); return true; }
EXP bool SteamAPI_ISteamUGC_SetItemTags(void* s, sw::Upd, const sw::Strings* t, bool) { hit(__func__); is(s, 5); string o; for (int i = 0; i < t->n; i++) o += string(i ? "," : "") + t->v[i]; K["etiquetas"] = o; return true; }
EXP sw::Call SteamAPI_ISteamUGC_SubmitItemUpdate(void* s, sw::Upd, const char*) { hit(__func__); is(s, 5); sw::ItemSent r{num("subir", 1), num("acuerdo") != 0, strtoull(K["actualiza"].c_str(), nullptr, 10)}; return later(r); }
EXP int SteamAPI_ISteamUGC_GetItemUpdateProgress(void* s, sw::Upd, uint64_t* a, uint64_t* b) { hit(__func__); is(s, 5); *a = 50; *b = 100; return 3; }
EXP sw::Call SteamAPI_ISteamUGC_UnsubscribeItem(void* s, sw::Item) { hit(__func__); is(s, 5); return 0; }
static std::vector<sw::Item> subs() { std::vector<sw::Item> v; const string t = K["suscriptos"]; size_t i = 0; while (i < t.size()) { size_t e = t.find(',', i); if (e == string::npos) e = t.size(); v.push_back(strtoull(t.substr(i, e - i).c_str(), nullptr, 10)); i = e + 1; } return v; }
EXP uint32_t SteamAPI_ISteamUGC_GetNumSubscribedItems(void* s, bool) { hit(__func__); is(s, 5); return (uint32_t)subs().size(); }
EXP uint32_t SteamAPI_ISteamUGC_GetSubscribedItems(void* s, sw::Item* o, uint32_t n, bool) { hit(__func__); is(s, 5); auto v = subs(); uint32_t k = 0; for (; k < n && k < v.size(); k++) o[k] = v[k]; return k; }
EXP uint32_t SteamAPI_ISteamUGC_GetItemState(void* s, sw::Item i) { hit(__func__); is(s, 5); return (uint32_t)num("estado:" + std::to_string(i), 1); }
EXP bool SteamAPI_ISteamUGC_GetItemInstallInfo(void* s, sw::Item i, uint64_t* z, char* f, uint32_t n, uint32_t* t) { hit(__func__); is(s, 5); const string c = K["carpeta:" + std::to_string(i)]; if (c.empty() || c.size() + 1 > n) return false; strcpy(f, c.c_str()); *z = 1000; *t = 1; return true; }
EXP bool SteamAPI_ISteamUGC_DownloadItem(void* s, sw::Item i, bool) { hit(__func__); is(s, 5); K["baja"] = std::to_string(i); return true; }
#endif

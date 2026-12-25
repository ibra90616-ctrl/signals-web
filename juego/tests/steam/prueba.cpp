// Prueba de la clase Steam contra la biblioteca de mentira. Uso: prueba_steam <caso> <carpeta con la biblioteca/> <carpeta de usuario/>
// Los casos los recorre herramientas/probar_steam.sh. Aca se compila steam.cpp con un AppID de ejemplo, no el del juego.
#define IG_STEAM_APPID 1234560
#ifdef PRUEBA_FINAL
#define IG_FINAL 1
#endif
#include "../../src/plat/steam.cpp"
#include <fstream>
using namespace ig;
static int nOk = 0, nBad = 0;
#define CHECK(c) do { if (c) nOk++; else { nBad++; printf("    FALLO %d: %s\n", __LINE__, #c); } } while (0)
static int (*cuenta)(const char*) = [](const char*) { return 0; }; static void (*poner)(const char*, const char*); static const char* (*leer)(const char*); static void (*aviso)(int, const void*, int); static int (*total)();
static bool tomar(const std::string& dir) { void* l = openLib(dir + kLib); if (!l) return false; auto g = [&](const char* n, auto& f) { void* p = symbol(l, n); memcpy(&f, &p, sizeof p); return p != nullptr; }; return g("falsa_cuenta", cuenta) && g("falsa_poner", poner) && g("falsa_leer", leer) && g("falsa_aviso", aviso) && g("falsa_total", total); }
static std::string L(const char* k) { return leer(k); } static int C(const char* k) { return cuenta((std::string("SteamAPI_") + k).c_str()); }
template <class T> static void avisa(const T& t) { aviso(T::ID, &t, (int)sizeof t); }
static void escribe(const std::string& p, const std::string& s) { fs::writeAtomic(p, s.data(), s.size()); }
static void reglas() { for (const char* e : {"ERROR sin iniciar", "ERROR canal", "ERROR aviso sin liberar", "ERROR liberar de mas", "ERROR resultado", "ERROR interfaz", "ERROR crear", "ERROR actualizacion"}) if (int n = cuenta(e)) { nBad++; printf("    FALLO: %s x%d\n", e, n); } else nOk++; }
static const char* COHETE = "{\"nombre\":\"Ñandú 1\",\"piezas\":[{\"id\":\"botella_2000\"},{\"id\":\"boquilla_217\"}]}";

int main(int argc, char** argv) {
    if (argc < 4) return 2; std::string caso = argv[1], dir = argv[2], user = argv[3]; fs::init(dir); fs::makeDirs(user); fs::setUserDir(user); Steam& s = Steam::get(); int avisos = 0; bool steamAvisa = false; s.onUnlock = [&](const Steam::Ach&, bool k) { avisos++; steamAvisa = k; }; std::string uf = user + "logros.json", un = "abc";
    if (caso == "sin" || caso == "rota") {   // sin biblioteca, o con un archivo que no es una biblioteca: todo sigue andando
        CHECK(!s.restartIfNeeded(dir)); CHECK(!s.init(dir)); CHECK(!s.on()); CHECK(!s.why().empty()); CHECK(s.list().size() >= 45); CHECK(s.lang() == -1); CHECK(s.unlock("PRIMER_AGUA")); CHECK(!s.unlock("PRIMER_AGUA")); CHECK(s.done("PRIMER_AGUA")); CHECK(avisos == 1 && !steamAvisa); CHECK(!s.unlock("NO_EXISTE"));
        s.add("vuelos", 99); CHECK(!s.done("CIEN_VUELOS")); s.add("vuelos"); CHECK(s.done("CIEN_VUELOS")); s.best("altura_km", 12.5); s.best("altura_km", 3); CHECK(s.stat("altura_km") == 12.5); s.best("altura_km", NAN); s.best("altura_km", INFINITY); CHECK(s.stat("altura_km") == 12.5);
        s.update(); s.presence("Menu", {}, "x"); s.textField(true, 0, 0, 1, 1); s.addShot("x.jpg", 1, 1); CHECK(!s.share("a", "b", COHETE, "x", {})); CHECK(!s.pauseAsked() && !s.shotAsked()); s.openAchievements(); static std::string web; s.openUrl = [](const char* u) { web = u; }; s.openWeb("https://example.com"); CHECK(web == "https://example.com"); s.shutdown(); std::string t; CHECK(fs::readText(uf, t) && t.find("PRIMER_AGUA") != std::string::npos && t.find("12.5") != std::string::npos);
    } else if (caso == "cerrado") {          // la biblioteca esta pero Steam no corre
        CHECK(tomar(dir)); poner("init", "2"); CHECK(!s.init(dir)); CHECK(!s.on()); CHECK(C("InitFlat") == 1); CHECK(total() == 1); CHECK(s.unlock("ORBITA")); s.update(); s.shutdown(); CHECK(total() == 1);
    } else if (caso == "relanzar") {         // se abrio el .exe suelto: Steam lo vuelve a abrir
        CHECK(tomar(dir)); poner("reinicio", "1"); CHECK(s.restartIfNeeded(dir)); CHECK(L("reinicio app") == "1234560"); poner("reinicio", "0"); CHECK(!s.restartIfNeeded(dir)); CHECK(C("RestartAppIfNecessary") == 2);
    } else if (caso == "desarrollo") {       // steam_appid.txt al lado: no relanza y usa ese numero (en la version final se ignora)
        CHECK(tomar(dir)); poner("reinicio", "1"); poner("app", IG_FINAL ? "1234560" : "480000");
        if (IG_FINAL) { CHECK(s.restartIfNeeded(dir)); CHECK(s.init(dir)); CHECK(s.appId() == 1234560); s.shutdown(); } else { CHECK(!s.restartIfNeeded(dir)); CHECK(C("RestartAppIfNecessary") == 0); CHECK(s.init(dir)); CHECK(s.appId() == 480000); CHECK(std::string(getenv("SteamAppId")) == "480000"); s.shutdown(); }
    } else if (caso == "vieja") {            // biblioteca de otra version, sin Workshop: esa parte se apaga y lo demas anda
        CHECK(tomar(dir)); CHECK(s.init(dir)); CHECK(s.on()); CHECK(s.unlock("KARMAN")); CHECK(C("ISteamUserStats_SetAchievement") == 1); CHECK(!s.share("a", "b", COHETE, "x", {})); s.unsubscribe(5); s.update(); s.shutdown(); reglas();
    } else if (caso == "completo") {
        escribe(uf, "{\"logros\":{\"SUPERSONICO\":1700000000,\"NO_VA_MAS\":1},\"estadisticas\":{\"vuelos\":7,\"velocidad\":900}}"); CHECK(tomar(dir)); poner("logro:KARMAN", "1"); poner("stat:vuelos", "3"); poner("stat:velocidad", "2500"); poner("sin publicar", "OLIMPO");
        CHECK(s.init(dir)); CHECK(s.on() && s.appId() == 1234560 && s.lang() == 0 && !s.deck()); CHECK(C("ManualDispatch_Init") == 1); CHECK(L("capturas propias") == "1");
        // Junta los logros guardados sin conexion con los de Steam, sin avisar de nuevo
        CHECK(s.done("KARMAN") && s.done("SUPERSONICO") && avisos == 0); CHECK(L("logro:SUPERSONICO") == "1" && C("ISteamUserStats_SetAchievement") == 1); CHECK(s.stat("vuelos") == 7 && s.stat("velocidad") == 2500); s.update(); CHECK(C("ISteamUserStats_StoreStats") == 1); CHECK(L("stat:vuelos") == "7"); CHECK(L("stat:velocidad") == "2500");
        // Logros: una sola vez, se guardan en el momento, y Steam muestra su propio aviso
        CHECK(s.unlock("ORBITA")); CHECK(!s.unlock("ORBITA")); CHECK(avisos == 1 && steamAvisa); CHECK(L("ultimo logro") == "ORBITA"); s.update(); CHECK(C("ISteamUserStats_StoreStats") == 2);
        // Estadisticas: en cada cuadro no se manda nada; las que llegan a la meta dan el logro
        int sets = C("ISteamUserStats_SetStatInt32") + C("ISteamUserStats_SetStatFloat"); for (int i = 0; i < 2000; i++) { s.best("altura_km", i * .1); s.update(); } CHECK(C("ISteamUserStats_SetStatInt32") + C("ISteamUserStats_SetStatFloat") == sets); CHECK(C("ISteamUserStats_StoreStats") == 2); s.add("vuelos", 20); CHECK(L("progreso") == "CIEN_VUELOS 27/100"); s.best("masa_t", 5200); CHECK(s.done("GIGANTE")); s.update(); CHECK(C("ISteamUserStats_StoreStats") == 3 && L("stat:masa_t") == "5200" && atof(leer("stat:altura_km")) > 199.8);
        // Presencia: junta los cambios y manda solo lo que cambio
        s.presence("Menu", {}, "En el menú"); s.presence("Vuelo", {{"cohete", "Ñandú 1"}, {"lugar", "Patio"}}, "Volando"); std::this_thread::sleep_for(std::chrono::milliseconds(2100)); s.update(); CHECK(L("rica:steam_display") == "#Vuelo" && L("rica:cohete") == "Ñandú 1" && L("rica:status") == "Volando"); int r0 = C("ISteamFriends_SetRichPresence"); CHECK(r0 == 4);
        s.presence("Vuelo", {{"cohete", "Ñandú 1"}, {"lugar", "Luna"}}, "Volando"); s.update(); CHECK(C("ISteamFriends_SetRichPresence") == r0); std::this_thread::sleep_for(std::chrono::milliseconds(2100)); s.update(); CHECK(C("ISteamFriends_SetRichPresence") == r0 + 1 && L("rica:lugar") == "Luna");
        // Superposicion: pausa una vez por apertura
        CHECK(!s.pauseAsked()); avisa(sw::Overlay{1, true, 1234560, 1}); s.update(); CHECK(s.overlay() && s.pauseAsked() && !s.pauseAsked()); avisa(sw::Overlay{0, true, 1234560, 1}); s.update(); CHECK(!s.overlay() && !s.pauseAsked());
        // Teclado: solo en Deck o Big Picture, y se esconde al salir del campo
        s.textField(true, 1, 2, 3, 4); CHECK(C("ISteamUtils_ShowFloatingGamepadTextInput") == 0); s.textField(false, 0, 0, 0, 0); poner("pantalla grande", "1"); CHECK(s.bigPicture()); for (int i = 0; i < 5; i++) s.textField(true, 10, 20, 300, 40, true); CHECK(C("ISteamUtils_ShowFloatingGamepadTextInput") == 1 && L("teclado") == "3 10 20 300 40"); s.textField(false, 0, 0, 0, 0); CHECK(C("ISteamUtils_DismissFloatingGamepadTextInput") == 1);
        // Capturas: la tecla de Steam pide una y F12 no la duplica
        aviso(sw::ShotAsked::ID, nullptr, 0); s.update(); CHECK(s.shotAsked() && !s.shotAsked()); s.addShot("/tmp/a.jpg", 1920, 1080, "Mar de la Tranquilidad"); s.addShot("/tmp/a.jpg", 1920, 1080); CHECK(C("ISteamScreenshots_AddScreenshotToLibrary") == 1 && L("captura") == "/tmp/a.jpg 1920x1080" && L("lugar") == "Mar de la Tranquilidad"); aviso(sw::ShotAsked::ID, nullptr, 0); s.update(); CHECK(!s.shotAsked());
        // Workshop: subir uno nuevo, volver a subirlo (actualiza el mismo) y errores
        std::string foto = user + "foto original.jpg"; escribe(foto, std::string(5000, 'x')); poner("acuerdo", "1"); CHECK(s.share("Ñandú 1", "Mi cohete", COHETE, foto, {"Agua", "Chico"})); CHECK(s.sharing().step == Steam::Share::Create); s.update(); CHECK(s.sharing().step == Steam::Share::Send || s.sharing().step == Steam::Share::Done); s.update(); CHECK(s.sharing().step == Steam::Share::Done && s.sharing().k == 1 && s.sharing().item == 7700000001ull && s.sharing().legal);
        CHECK(L("titulo") == "Ñandú 1" && L("descripcion") == "Mi cohete" && L("etiquetas") == "Agua,Chico" && L("visible") == "0" && L("datos").find("\"piezas\":2") != std::string::npos); std::string c; CHECK(fs::readText(L("contenido") + "/cohete.json", c) && c == COHETE); CHECK(fs::exists(L("foto")) && L("foto").find("subida") != std::string::npos);
        poner("acuerdo", "0"); CHECK(s.share("Ñandú 1", "Mejorado", COHETE, foto, {})); s.update(); s.update(); CHECK(s.sharing().step == Steam::Share::Done && C("ISteamUGC_CreateItem") == 1 && L("actualiza") == "7700000001" && L("descripcion") == "Mejorado" && !s.sharing().legal);
        poner("subir", "25"); CHECK(s.share("Otro", "", COHETE, foto, {})); s.update(); s.update(); CHECK(s.sharing().step == Steam::Share::Failed && s.sharing().err[0].find("foto") != std::string::npos && C("ISteamUGC_DeleteItem") == 1); poner("subir", "1"); poner("crear cortado", "1"); CHECK(s.share("Otro", "", COHETE, foto, {})); s.update(); CHECK(s.sharing().step == Steam::Share::Failed && s.sharing().err[1].find("connection") != std::string::npos); poner("crear cortado", "0");
        CHECK(!s.share("Vacio", "", "{}", foto, {}) && s.sharing().step == Steam::Share::Failed); CHECK(!s.share("Sin foto", "", COHETE, user + "nada.jpg", {}));
        // Workshop: bajar. Uno bueno, uno que no es un cohete y uno todavia sin bajar
        std::string w = user + "workshop de prueba/"; fs::makeDirs(w + "111"); fs::makeDirs(w + "222"); escribe(w + "111/cohete.json", COHETE); escribe(w + "111/foto.jpg", "foto"); escribe(w + "222/cohete.json", std::string(200, '[')); poner("suscriptos", "111,222,333"); poner("estado:111", "5"); poner("estado:222", "5"); poner("estado:333", "1"); poner("carpeta:111", (w + "111").c_str()); poner("carpeta:222", (w + "222").c_str());
        int v0 = s.itemsVersion(); avisa(sw::SubsChanged{1234560}); s.update(); std::string d = Steam::workshopDir(); CHECK(s.itemsVersion() == v0 + 1 && fs::exists(d + "111.json") && fs::exists(d + "111.jpg") && !fs::exists(d + "222.json") && L("baja") == "333"); avisa(sw::ItemHere{1234560, 111, 0, 0}); s.update(); CHECK(s.itemsVersion() == v0 + 1); poner("suscriptos", "222"); avisa(sw::SubsChanged{1234560}); s.update(); CHECK(s.itemsVersion() == v0 + 2 && !fs::exists(d + "111.json") && !fs::exists(d + "111.jpg") && fs::exists(d + "compartidos.json"));
        s.openItem(111); CHECK(L("web") == "https://steamcommunity.com/sharedfiles/filedetails/?id=111"); s.openWorkshop(); CHECK(L("web") == "https://steamcommunity.com/app/1234560/workshop/"); s.openAchievements(); CHECK(L("superposicion") == "achievements"); CHECK(!s.craftOk("[]") && !s.craftOk("") && s.craftOk(COHETE));
        // Avisos raros: de otro juego, cortos o desconocidos
        aviso(9999, "abc", 3); aviso(sw::Overlay::ID, "\1", 1); aviso(sw::CallDone::ID, nullptr, 0); s.update(); CHECK(s.overlay()); avisa(sw::CallDone{424242, sw::ItemMade::ID, 16}); s.update(); CHECK(C("ManualDispatch_GetNextCallback") - C("ManualDispatch_FreeLastCallback") == C("ManualDispatch_RunFrame"));
        // Se cierra Steam con el juego abierto: sigue sin conexion y no llama mas
        aviso(sw::Closing::ID, nullptr, 0); s.update(); CHECK(!s.on() && C("Shutdown") == 1); int t0 = total(); CHECK(s.unlock("ACOPLE")); s.update(); s.presence("Menu", {}, ""); s.shutdown(); CHECK(total() == t0); std::string t; CHECK(fs::readText(uf, t) && t.find("ACOPLE") != std::string::npos && t.find("KARMAN") != std::string::npos); reglas(); printf("    llamadas a la biblioteca de mentira: %d\n", total());
    } else if (caso == "cierre") {           // cierre normal: guarda lo pendiente y se despide
        CHECK(tomar(dir)); poner("mazo", "1"); poner("idioma", "german"); CHECK(s.init(dir)); CHECK(s.deck() && s.lang() == 1); s.textField(true, 0, 0, 9, 9); CHECK(L("teclado") == "0 0 0 9 9"); s.update(); int n0 = C("ISteamUserStats_StoreStats"); s.add("vuelos"); s.shutdown(); CHECK(C("ISteamUserStats_StoreStats") == n0 + 1 && L("stat:vuelos") == "1" && C("ISteamFriends_ClearRichPresence") == 1 && C("ISteamUtils_DismissFloatingGamepadTextInput") == 1 && C("Shutdown") == 1); s.shutdown(); CHECK(C("Shutdown") == 1); reglas();
    } else return 2;
    printf("  %s: %d bien, %d mal\n", caso.c_str(), nOk, nBad); return nBad ? 1 : 0;
}

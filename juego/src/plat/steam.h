// Ignis — Steam: logros, estadisticas, presencia, superposicion, teclado en pantalla, capturas y Workshop.
// La biblioteca (steam_api64.dll o libsteam_api.so, al lado del ejecutable) se carga al arrancar. Si no esta, o si Steam no corre,
// el juego sigue igual: los logros y las estadisticas quedan en la carpeta del usuario y se mandan la proxima vez que haya Steam.
// Todo se llama desde el hilo principal.
#pragma once
#include "core/core.h"

namespace ig {

class Steam : NoCopy {
public:
    static Steam& get();

    // ---------- Ciclo ----------
    bool restartIfNeeded(const std::string& exeDir);   // antes de abrir la ventana. Verdadero: Steam va a abrir el juego de nuevo y hay que salir ya, con codigo 0
    bool init(const std::string& exeDir);              // despues de fs::init y fs::setUserDir. Devuelve si quedo conectado
    void update();                                     // una vez por cuadro
    void shutdown();                                   // al cerrar, antes de Platform::shutdown
    bool on() const { return on_; } u32 appId() const { return app_; } const std::string& why() const { return why_; }   // why: por que no esta conectado

    // ---------- Logros y estadisticas (datos/logros.json; andan con y sin Steam) ----------
    struct Ach { std::string id, name[2], desc[2], when, icon, stat; double goal = 0, date = 0; bool hidden = false, done = false; };   // name y desc: 0 espanol, 1 ingles. date: segundos Unix
    const std::vector<Ach>& list() const { return ach_; }
    bool unlock(const char* id);                       // verdadero solo la vez que se gana
    bool done(const char* id) const;
    void add(const char* stat, double v = 1);          // estadisticas que suman (vuelos, piezas perdidas)
    void best(const char* stat, double v);             // estadisticas que guardan el mejor valor (altura, velocidad). Barata: se puede llamar en cada cuadro
    double stat(const char* id) const;
    std::function<void(const Ach&, bool steamShows)> onUnlock;   // para el aviso en pantalla; steamShows: Steam ya muestra el suyo
    void resetAll();                                   // borra todo (solo para probar; en la version final no hace nada)

    // ---------- Presencia: lo que ven los amigos en su lista ----------
    // token: nombre definido en tienda/steam/presencia.vdf, sin el numeral ("Vuelo"). vars: valores de sus %variables%. plain: el mismo texto ya armado.
    void presence(const char* token, const std::vector<std::pair<std::string, std::string>>& vars, const std::string& plain);

    // ---------- Cliente ----------
    int lang() const { return lang_; }                 // idioma elegido en Steam: 0 espanol, 1 cualquier otro, -1 sin Steam
    bool deck() const { return deck_; } bool bigPicture() const;
    bool overlay() const { return overlay_; }          // la superposicion esta abierta
    bool pauseAsked() { bool p = pause_; pause_ = false; return p; }   // verdadero una vez por cada apertura: el vuelo se pone en pausa
    void openAchievements(); void openWeb(const std::string& url);     // en la superposicion o, si esta apagada, con openUrl
    void (*openUrl)(const char*) = nullptr;            // navegador del sistema (Platform::openUrl)
    // Llamar en cada cuadro con el estado del campo de texto: muestra y esconde el teclado en Steam Deck y en modo Big Picture. Lugar en pixeles.
    void textField(bool active, int x, int y, int w, int h, bool number = false);

    // ---------- Capturas ----------
    bool shotAsked() { bool s = shotAsk_; shotAsk_ = false; return s; }   // el jugador apreto la tecla de captura de Steam: sacarla con lo mismo que usa F12
    void addShot(const std::string& jpg, int w, int h, const std::string& place = "");   // agrega un archivo JPG o PNG a la biblioteca de capturas

    // ---------- Workshop: compartir cohetes. ESCRITO Y PROBADO SOLO CONTRA UNA BIBLIOTECA DE MENTIRA (ver tests/steam) ----------
    struct Share { enum Step : u8 { Idle, Create, Send, Done, Failed } step = Idle; float k = 0; u64 item = 0; bool legal = false; std::string name, err[2]; };   // legal: falta que acepte el acuerdo de Workshop
    bool share(const std::string& name, const std::string& desc, const std::string& json, const std::string& photo, const std::vector<std::string>& tags);   // photo: JPG de menos de 1 MB. Si ya se compartio uno con ese nombre, lo actualiza
    const Share& sharing() const { return sh_; }
    void openItem(u64 id); void openWorkshop(); void unsubscribe(u64 id);
    // Los cohetes a los que el jugador se suscribio quedan copiados y revisados en userDir()/taller/<numero>.json (con <numero>.jpg), asi se usan tambien sin conexion.
    static std::string workshopDir() { return fs::userDir() + "taller/"; }
    int itemsVersion() const { return itemsV_; }       // cambia cuando llega o se va un cohete: volver a leer la carpeta
    static bool craftOk(const std::string& json, std::string* why = nullptr);   // un archivo de otra persona: tamano, profundidad y forma razonables

private:
    struct Api; Api* a_ = nullptr; bool on_ = false, deck_ = false, overlay_ = false, pause_ = false, shotAsk_ = false, kb_ = false, field_ = false, final_ = false; int lang_ = -1, itemsV_ = 0; u32 app_ = 0; std::string why_, shotPath_;
    struct Stat { std::string id, name[2]; bool best = false, whole = true; double v = 0, sent = -1; }; std::vector<Ach> ach_; std::vector<Stat> st_; std::unordered_map<std::string, int> ai_, si_;
    bool dirty_ = false, store_ = false, now_ = false; double tLocal_ = 0, tStore_ = -1e9, tRich_ = -1e9, tShot_ = -1e9; std::map<std::string, std::string> rich_, richSent_;
    Share sh_; bool fresh_ = false; u64 upd_ = 0; std::string shDesc_, shMeta_; std::vector<std::string> shTags_;
    bool load(const std::string& exeDir); void loadList(); void saveLocal(); void pull(); void store(); void pump(); void handle(int id, const u8* d, int n); void result(int id, const u8* d, int n, bool failed);
    void check(const Stat& s); void refreshItems(); void send(); void shareFail(int r); std::unordered_map<u64, int> calls_;
};

} // namespace ig

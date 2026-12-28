// Ignis — aplicacion: ventana, opciones, teclas, escenas (menu, taller, vuelo), partidas guardadas y bucle principal.
#pragma once
#include "game/fx.h"
#include "gfx/ui.h"
#include "audio/audio.h"
#include "game/site.h"
#include "game/skyframe.h"
#include "sim/stats.h"
#include "sim/autopilot.h"

namespace ig {

// Acciones que el jugador puede cambiar de tecla.
enum class Act : int { PitchDn, PitchUp, YawL, YawR, RollL, RollR, ThrUp, ThrDn, ThrMax, ThrCut, Stage, Sas, Rcs, Fwd, Back, Left, Right, Up, Down, Gear, Lights, Brakes, Panels, Abort, Map, Camera, Eva, WarpUp, WarpDn, WarpStop, QuickSave, QuickLoad, HideUi, Pause, NextShip, COUNT };
struct ActInfo { const char *id, *es, *en; int key, pad; }; const ActInfo& actInfo(Act a);

struct Settings {
    int lang = -1, w = 1600, h = 900, quality = 2, joints = 1; bool full = true, vsync = true; float ui = 1, fov = 60, sens = 1; bool invY = false, shake = true, hints = true, countdown = true, guard = true, failures = true, limitIgn = false; RenderCfg gfx; float fx = 1; int build = 1; bool autoSep = true, autoDrop = false;   /* poner los separadores solo en el taller; soltar solas las etapas vacias volando a mano */  // build: como se arma en el taller: 0 rapido, 1 facil, 2 todas las piezas
    float vMaster = .8f, vSfx = 1, vMusic = .55f, vUi = .6f, vAmb = .8f; int keys[(int)Act::COUNT]{}, pads[(int)Act::COUNT]{};
    Settings(); void preset(int q); void load(); void save() const;
};

struct Scene { virtual ~Scene() {} virtual void enter() {} virtual void leave() {} virtual void update(double dt) = 0; virtual void frame(FrameDesc& f) = 0; virtual void ui() = 0; virtual void back() {} virtual std::string info() { return ""; } virtual bool orden(const std::vector<std::string>&) { return false; } /* ordenes propias en los guiones de prueba */ };   // frame: camara y todo lo que se dibuja; back: tecla Escape; info: resumen para los guiones de prueba

// Lugares donde se puede empezar un vuelo (datos/lugares.json).
struct Place { std::string id, name[2], desc[2], site, ground; BodyId body = EARTH; double lat = 0, lon = 0, yaw = 0, alt = 0, inc = 0; int level = 0; double maxL = 0, maxD = 0; bool orbit = false, land = false; std::string near; int mode = 0; };   // maxL y maxD: lo que entra; near: nave de catalogo que ya esta ahi; land: losas para aterrizar, no se despega desde ahi
// Cohetes guardados y de catalogo.
constexpr int NAVES_N = 12;   // miniaturas de cohetes por lado del atlas
struct CraftFile { std::string path, name, note[2], cat; int year = 0; bool stock = false; double mass = 0, len = 0, width = 0; int parts = 0, level = 0; Craft craft; int cell = -1; };

struct FlightStart { Craft craft; std::string place; double hour = -1; Weather wx; float clouds = .35f; bool resume = false; u32 vessel = 0; bool pilot = false; };   // pilot: al despegar, el piloto automatico lo lleva a orbita; hour: -1 = la hora que sea; resume: seguir con una nave que ya esta en el mundo

class App : NoCopy {
public:
    static App& get(); int run(int argc, char** argv);
    Platform plat; Input in; Settings set; World world; double fxClouds = .35; std::vector<Place> places, nearby; void findNearby(); Craft design; std::string saveName;   // design: lo que hay en el taller; nearby: al lado de las naves que ya estan en orbita, para armar estaciones
    void go(std::unique_ptr<Scene> s, bool fade = true); void quit() { if (!azarN_) quit_ = true; } bool pressed(Act a) const; bool held(Act a) const; float axis(Act neg, Act pos) const; std::string keyName(Act a) const;
    float toastY = 84; /* donde empiezan los avisos: la escena lo baja, cuadro a cuadro, si ahi tiene algo suyo */ void toast(const std::string& s, const char* icon = "info", vec4 c = th::blue, double secs = 4); const Place* place(const std::string& id) const;
    void applySettings(); void simRules(); void settingsUi(bool& open); void guideUi(bool& open, int page = -1); bool confirm(int id, const std::string& title, const std::string& text, const std::string& yes); void ask(int id) { ask_ = id; }                      // confirm: true cuando se acepta; antes hay que llamar a ask(id)
    bool window(Rect& r, float w, float h, const std::string& title, const char* icon, bool* open = nullptr);                                                                                            // ventana centrada con el fondo oscurecido; deja en r el interior
    // cohetes
    std::vector<CraftFile>& crafts(bool reload = false); bool saveCraft(const Craft& c, std::string* err = nullptr); void deleteCraft(const std::string& path); void craftThumb(CraftFile& c); void craftPhoto(const CraftFile& c); Texture craftBig; std::string bigOf_; Texture craftAtlas, partAtlas; vec4 cellUv(int cell, int n) const; int partCell(const PartDef& d); void thumbsPump(double budgetMs); Texture faceAtlas; int faceCell(const std::string& model, double size = 1);   // faceCell: retrato de una persona, -1 si falta el modelo
    // partidas
    bool saveWorld(const std::string& file); bool loadWorld(const std::string& file); std::vector<std::pair<std::string, std::string>> saves() const; Json extra = Json::object();   // extra: progreso de la historia
    double hud = 1; bool hideUi = false, pauseReq = false; int shots = 0; std::string shotPath; bool test = false; double clock = 0;
    void sound(Snd s, float vol = 1, float pitch = 1) { Audio::get().play(s, vol, pitch); }
private:
    bool boot(int argc, char** argv); void loading(float k, const std::string& what); void loop(); void overlay(); bool script(double& dt); void parseKeys();
    std::unique_ptr<Scene> sc_, next_; float fade_ = 0, hold_ = 0; double hold0_ = 0; int fresh_ = 2; bool quit_ = false, fading_ = false; /* hold_: segundos que la pantalla espera a que cargue el suelo; fresh_: cuadros desde que entro la escena */ struct Toast { std::string s; const char* icon; vec4 c; double t, dur; }; std::vector<Toast> toasts_; int ask_ = 0, bindAct_ = -1, setTab_ = 0; std::vector<CraftFile> crafts_; bool craftsOk_ = false; std::vector<int> partDone_; std::vector<std::string> faces_; int thumbAt_ = 0, craftCell_ = 0;
    std::vector<std::vector<std::string>> guion_; size_t gi_ = 0; double gwait_ = 0, gdt_ = 0; int gframes_ = 0, ghold_ = 0, gdrag_ = 0, gdn_ = 0; vec2 gm0_, gm1_; bool skipDraw_ = false, noGfx_ = false; double skipLeft_ = 0; int azar_ = 0, azarN_ = 0; u32 azarS_ = 1; float azarD_ = .2f; void azar(float k);
};
std::unique_ptr<Scene> makeMenu(); std::unique_ptr<Scene> makeEditor(); std::unique_ptr<Scene> makeFlight(FlightStart s); std::unique_ptr<Scene> makeStory();
const char* bodyName(BodyId b); const char* bodyIcon(BodyId b);

} // namespace ig

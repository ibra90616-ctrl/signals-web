// Ignis — vuelo: cuenta regresiva, mandos, camaras, tablero, avisos, sonido y paso del tiempo.
#pragma once
#include "game/map.h"
#include "game/partinfo.h"
#include "game/story.h"
#include "sim/feats.h"
#include "game/walker.h"

namespace ig {

// Un lugar con edificios sobre el cuerpo que se mira.
struct SiteI { const Place* p = nullptr; SiteDef def; SiteFrame fr; SiteState st; bool ok = false; };
enum class Cam : int { Chase, Ground, Flyby, Board, Ship, COUNT };

double solarHour(BodyId b, double lon, double t);                              // hora solar del lugar, 0..24
double timeForHour(BodyId b, double lon, double t0, double hour);              // proxima vez (desde t0) que el lugar tiene esa hora
const char* partVerb(const World& w, const Vessel& v, int i);                  // que haria el boton de esa pieza ahora ("Encender", "Desplegar"...); nullptr si no hace nada

class FlightScene : public Scene {
public:
    explicit FlightScene(FlightStart s); ~FlightScene() override; void enter() override; void leave() override; void update(double dt) override; void frame(FrameDesc& f) override; void ui() override; void back() override;
private:
    App& A = App::get(); World& W = App::get().world; Story& S = Story::get(); struct Buscadas { std::vector<Obstacle> v; BodyId b = EARTH; dvec3 c; std::atomic<bool> done{false}; }; std::shared_ptr<Buscadas> busca_; dvec3 rocaC_; double rocaT_ = 0; Json sBefore_, sRevert_; float goalsH_ = 0; double doneT = 0; Autopilot ap; std::map<u32, Autopilot> park_; std::set<u32> known_, otra_; Nav nav; MapView map{A, W, ap, nav}; Walker walk{A, W}; FlightStart st;
    enum class Ph { Pad, Count, Fly } ph = Ph::Pad; double cnt = 0, cnt0 = 3, phT = 0, radioT = 0; int cntI = 99, pumpN = 0; bool paused = false, mapOn = false, resultsOn = false, setts = false, guide = false, saveDlg = false, big = false, lit = false; std::string revert_, before_, launchPlace; double launchT = 0; u32 firstId = 0;
    std::vector<SiteI> sites; Place bargeP_; int backTo = 0, padN_ = 0; int home = -1; BodyId sitesBody = NO_BODY; dvec3 camC; double skip_ = 0, skipTo = 0, skipFrom = 0; bool canSkip(); void skipUi();   // esperas largas: la pantalla se apaga y aparece mas tarde
    double boxT = 0, armT = 0, tiltT = 0, crewT = 0, clampT = 0, deluge = 0; dquat br; View view; dvec3 camP, lastFix; bool camSet = false; Cam cam = Cam::Chase; int board = -1; double cy = 2.4, cp = .12, cd = 20, cdS = 20, cfov = 1, camNoise = 0, hovT = 0, teS = 0; dvec3 flyP, teD{0, 0, 1}; double flyT = 0; Rng rg{77}; dvec3 inp;
    struct Log { double met; std::string s; const char* ic; vec4 c; double t = 0; int n = 1; }; std::vector<Log> log; int spd = 0; bool spdSet = false, agl = false, aglSet = false; int side = -1; int selP = 0, hovP = 0; bool press = false; vec2 pressAt; int xfA = 0, xfB = 0, xfProp = -1; bool xferOn = false, ventOn = false; double xfDone = 0; std::string alarm; int alarmLv = 0; double alarmT = 0; int apSel = 0; ApParams apP; bool apInit = false; double takeT = 0; std::string warpWhy; double warpWhyT = 0, planT = 0; BurnPlan plan; NextStage nx_; double nxT_ = -1e9, nxS_ = 0; u64 nxK_ = 0; std::string nxW_[2]; float nxA_ = 0; double deadT = 0; Flight best; bool landed = false, launched = false, shown = false; double landT = 0; BodyId soiB = NO_BODY, startB = EARTH; std::vector<NozzleW> noz; double qPeak = 0, dist0 = 0, dvT = 0; bool qDone = false, karman = false, orbited = false, crashed = false, twrTold = false; dvec3 padFix; double tw = 0, dvLeft = 0; std::string saveName_; u64 seedK = 1; int shipSel = 0; double touchV = 0; bool apWait_ = false; ApParams apQ_;
    Vessel* V() { return W.active(); }
    // flight.cpp
    double tIn_ = 0; static bool onWheels(const Vessel& v); void begin(); void loadSites(BodyId b); void putInOrbit(const Place& p, Vessel&& v); void boxes(); void rocks(); void controls(double dt); void pideMotor(); double thrA_ = 0; bool ahorro_ = false; void stageKey(); void nextStep(); void countdown(double dt); void events(); void cameraStep(double dt); void soundscape(double dt); void music(); void say(const std::string& s, const char* ic = "info", vec4 c = th::txt); void warn(const std::string& s, int lv); void warp(int dir); void lift(); void revert(); void quickSave(); void keepPlan(); void quickLoad(); void afterLoad(); void focusOn(u32 id); void cambioFoco(u32 antes); void nextShip(); void refreshNav(double dt); void checks(double dt); void toWorkshop(bool keep); void finish(); int pickPart(const dvec3& ro, const dvec3& rd); dvec3 ray(vec2 m) const; dvec3 fix(const Vessel& v) const { return rotInv(br, v.r); } bool project(const dvec3& p, vec2& s) const; void setCam(Cam c); void groundSpot(); std::vector<int> lenses(const Vessel& v) const; void toggle(int part); void burnAir(FrameDesc& f); std::string partName(const Vessel& v, int uid) const;
    // flight_ui.cpp
    bool plain(const Vessel& v) const; bool boosterCan(const Vessel& v) const; int boosterHow(const Vessel& v) const; void pilotInit(const Vessel& v); void others(double dt); dvec3 landSpot(bool next); dvec3 padFree(const SiteI& z, size_t desde); void addBarge(double lat, double lon); void sendHome(Vessel& o); double warpCap(std::string* why = nullptr); void topLeft(Vessel& v); void topMid(Vessel& v); void ballPanel(Vessel& v); void stagePanel(Vessel& v); void rightSide(Vessel& v); void partPopup(Vessel& v); void apPanel(Rect r, Vessel& v); void orbitPanel(Rect r, Vessel& v); void resPanel(Rect r, Vessel& v); void undockPort(Vessel& v, int uid); void shipsPanel(Rect r, Vessel* v); void logPanel(Rect r); void goalsPanel(Rect r); void pauseMenu(); void results(); void padHint(Vessel& v); void nextLine(Vessel& v); void markers(Vessel& v); void toolbar(Vessel& v);
};

} // namespace ig

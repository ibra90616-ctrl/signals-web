// Ignis — taller: armar el cohete pieza por pieza con el raton (encastre, simetria, etapas, pintura, informe) y mandarlo a volar.
#pragma once
#include "game/story.h"
#include "sim/facil.h"

namespace ig {

constexpr float LW = 408, RW = 404, TOPH = 58, BOTH = 60, GAP = 12;   // paneles del taller: anchos de los costados, altos de las barras y separacion
// Donde quedaria la pieza que se lleva en la mano.
struct Snap { bool ok = false, node = false, wrap = false; int target = -1; Attach at; double D = 0; std::vector<int> slots; };   // wrap: hace falta un separador radial en el medio; slots: todos los lugares de una placa de motores

class Editor : public Scene {
public:
    void enter() override; void leave() override; void update(double dt) override; void frame(FrameDesc& f) override; void ui() override; void back() override; std::string info() override;
private:
    App& A = App::get(); Story& S = Story::get(); Craft& c = App::get().design; double costAll = 0, costProp = 0; std::vector<const PartDef*> locked; float jobH_ = 0; bool jobOpen_ = true; std::vector<Craft> loose; Craft held, heldSrc; bool holding = false, fresh = false, dragging = false, moved = false; dquat turn; double heldK = 1; Snap snap;
    int symN = 1; bool mirror = false, snapAng = true, autoSize = true, xray = false, autoSt = true, markers = true, dims = false; int sel = 0, hov = 0, tab = 0, cat = 0, env = -1; bool lib = false, launch = false, setts = false, lab = false; std::string find;
    double yaw = -1.1, pitch = .16, camD = 3; dvec3 tgt, O; double oz = 0; bool probe = true, press = false, first = true; vec2 pressAt; int pressUid = 0; CraftStats st; bool dirty = true; double dirtyT = 0; View view; double fitT = 0; dvec3 tgtW; double distW = 3, hold = 0;
    struct Undo { Craft c; std::vector<Craft> l; bool a; }; std::vector<Undo> undo_, redo_; u32 lastU = 0; double lastUT = -9;
    std::vector<MeshDraw> ds; std::vector<std::vector<const PartDef*>> cats; int stDrag = 0; std::vector<int> stUids; vec2 stFrom; std::string place = ""; double hour = 10; float wind = .15f, clouds = .3f; int libSel = -1; bool pilot_ = App::get().set.build < 2; double libOff = 0; Craft paintClip; Paint brush; bool painting = false; int labMode = 0; std::vector<vec2> labC[4]; int pick3 = 0;
    Texture desAt_; std::vector<char> desDone_; u64 desKey_ = 0; Paint desPaint_; int colSel_ = 0; double hueKeep_ = 0, distTab_ = 0, paintH_ = 0, repH_ = 0, libT_ = -9, labQ_ = 0; std::vector<vec2> labW_[2], labA_[2];
    // armado facil y rapido (editor_facil.cpp)
    std::vector<facil::Falta> miss_; facil::Pide need_; int needV_ = -1; facil::Que ecat_ = facil::Que::Motor; int eN_[16] = {}, eShown_ = -1; float chkH_ = 0; double ePartH_ = 0; bool eOrb_ = false; Craft prev_; dvec3 prevO_; bool prevOn_ = false; std::string prevK_; double prevT_ = 0; int ver_ = 0; const PartDef* eDrag_ = nullptr; bool eDragOn_ = false, eDragLiq_ = false; facil::Receta rec_; int recTheme_ = 0, recVer_ = -1; std::string recName_; std::vector<const PartDef*> eList_; std::string eKey_;
    bool easy() const { return A.set.build < 2; } facil::Hay have() const; void modeTabs(Rect& in); void easyPanel(Rect r); void easyStart(Rect r); void easyCheck(Rect r); void quickPanel(Rect r); void easyPart(Rect r); bool easyCount(Rect r, facil::Que q); void easyPlace(const PartDef* d, int n); bool easyDo(u32 key, int say, const std::function<facil::Hecho(Craft&)>& f); void easyFix(int cod); void easyRemove(int uid); void easyPreview(const PartDef* d, int n); void quickBuild(bool nuevo);
    // cortar: donde se separa el cohete (editor_cortes.cpp)
    bool cutOn_ = false; int cutV_ = -1, cutH_ = -1, cutLack_ = 0, wordV_ = -1; std::vector<facil::Corte> cuts_; std::unordered_map<int, dvec3> cutD_; std::vector<std::array<std::string, 2>> words_;   // cutH_: corte apuntado; cutLack_: cuantos faltan; cutD_: cuanto se corre cada pieza para mostrar lo que se va; words_: que hace cada etapa, en palabras
    const std::vector<facil::Corte>& cuts(); const std::vector<std::array<std::string, 2>>& words(); std::string word(int stage); void cutMode(bool on); void cutDo(int i); void cutAll(); void cutAuto(const std::vector<facil::Corte>& antes); void cutStep(double dt); void cutOverlay(); void cutBar(); void cutRow(Rect b);
    // editor.cpp
    void push(u32 key = 0); void doUndo(bool redo); void changed(); void fit(bool now = false); View viewAt(const dvec3& T, double cam) const; int envFor() const; void setEnv(int e); dvec3 ray(vec2 m) const; bool project(const dvec3& p, vec2& s) const; int pick(const dvec3& ro, const dvec3& rd, double& t, dvec3& lp, int* inLoose = nullptr) const; bool hidden(const CraftPart& p) const;
    void take(const PartDef& d); void grab(int uid, bool copy); void drop(); void cancel(); Snap findSnap(const dvec3& ro, const dvec3& rd, vec2 m); void merge(Craft& t, const Craft& h, const Snap& s, std::vector<int>* added) const; Craft sized(const Snap& s) const; void removePart(int uid); std::vector<int> sibs(const Craft& k, int i) const; bool nodeFree(const Craft& k, int i, int n, bool shell) const; void reroot(int uid); void keys();
    dvec3 tgtDrop() const;
    template <class F> void each(int uid, F f) { int i = c.index(uid); if (i < 0) return; for (int k : sibs(c, i)) f(c.parts[(size_t)k]); }
    // editor_ui.cpp
    void palette(Rect r); void dropHere(Rect r); void topBar(Rect r); void rightPanel(Rect r); void stagesTab(Rect r); void partTab(Rect r); void paintTab(Rect r); void reportTab(Rect r); void bottomBar(Rect r); void jobPanel(Rect r); void overlay3d(); void pumpDesigns(); void card(const PartDef& d, float y); void library(); void launchDlg(); void labDlg(); bool num2(Rect& r, const char* label, double& v, double lo, double hi, const std::string& shown, double step = 0, bool log = false); void resize(CraftPart& p, double D, double L, double D2);
};
} // namespace ig

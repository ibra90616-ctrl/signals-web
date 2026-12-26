// Ignis — modo historia: capitulos, trabajos, plata, tienda, empresas del grupo y calendario. La pantalla esta en storyui.cpp.
#pragma once
#include "game/app.h"
#include "sim/goals.h"
#include <map>
#include <set>

namespace ig {

struct SPerson { std::string id, name[2], role[2], model; double h = 1; };
struct SLine { std::string who, txt[2], from[2]; };                                         // who vacio: cartel de capitulo; from: habla por radio desde ahi (vacio: esta en el lugar)
struct SChapter { std::string id, name[2], desc[2], place; double hour = 12, money = 0, jump = 0; bool found = false; std::vector<SLine> intro, fin; std::vector<std::string> cast; };   // cast: quienes andan por ahi en la pantalla principal
struct SJob {
    std::string id, who, name[2], desc[2], hint[2], craft; int chap = 0, days = 3; std::vector<std::string> req, finalReq, lend, give; std::vector<Goal> goals; double pay = 0, rep = 0; bool final = false, multi = false, people = false, gen = false; std::vector<SLine> fin;   // lend: piezas que pone el cliente; give: mejoras de regalo; multi: se puede cumplir en varios vuelos
};
struct SUp { std::string id, who, name[2], desc[2]; int chap = 0, weeks = 0; double cost = 0; bool prize = false; std::vector<std::string> req, parts; };
struct SFirm { std::string id, icon, name[2], desc[2]; int chap = 0; std::vector<double> cost, gain; Json ef; };

struct FlightBill { double parts = 0, prop = 0, back = 0, pay = 0; bool done = false; std::string job; };          // cuenta de un vuelo: piezas, propelente, lo que se recupera, lo que se cobra

class Story : NoCopy {
public:
    static Story& get(); bool ready(); bool on = false;
    std::vector<SPerson> people; std::vector<SChapter> chapters; std::vector<SJob> jobs, tmpl; std::vector<SUp> ups; std::vector<SFirm> firms;
    // ---- estado (se guarda) ----
    std::string player, company, slot; int chap = 0; double money = 0, rep = 0, debt = 0; std::set<std::string> done, have; std::map<std::string, int> lvl; std::string active; std::vector<u8> keep; std::vector<SJob> board; int genN = 1, flights = 0, lost = 0, streak = 0; double weekT = 0, bestAlt = 0, startT = 0, boardT = 0; bool ended = false;
    struct Entry { double t = 0; std::string txt[2]; double sum = 0; }; std::vector<Entry> book; std::vector<SLine> talk; std::vector<std::string> marks;   // book: cuentas y noticias; talk: lo que falta que digan
    Tracker trk; FlightBill bill; Rng rg{2027};
    // ---- partidas ----
    void start(const std::string& player, int slotN); bool resume(const std::string& slot); void save(); void leave(); bool sync(); std::vector<std::pair<std::string, Json>> slots() const;
    // ---- consultas ----
    const SPerson* person(const std::string& id) const; const SJob* job(const std::string& id) const; const SJob* job() const { return active.empty() ? nullptr : job(active); } const SChapter& chapter() const { return chapters[(size_t)clampv(chap, 0, (int)chapters.size() - 1)]; } std::vector<const SJob*> open() const; std::vector<const SUp*> shop() const; bool upOk(const SUp& u, std::string* why = nullptr) const;
    bool partOk(const PartDef& d) const; std::string partWhy(const PartDef& d) const; const SUp* partUp(const PartDef& d) const; std::vector<const PartDef*> missing(const Craft& c) const; bool placeOk(const Place& p, std::string* why = nullptr) const; bool lent(const PartDef& d) const;
    double partCost(const CraftPart& p) const; double propCost(const CraftPart& p) const; double cost(const Craft& c, double* prop = nullptr) const; double payOf(const SJob& j) const; int firmLevel(const std::string& id) const { auto i = lvl.find(id); return i == lvl.end() ? 0 : i->second; } double weekly(double* in = nullptr, double* out = nullptr) const; double credit() const; int staff() const; std::string firmName(const SFirm& f) const;
    // ---- acciones ----
    void accept(const std::string& id); void drop(); bool buy(const SUp& u); bool grow(const SFirm& f); void borrow(double x); void repay(); void days(double n, bool jump = false); void note(const std::string& es, const std::string& en, double sum = 0);
    // ---- vuelo ----
    void launch(const Craft& c, World& w, u32 id, u32 first); void follow(World& w, double dt); void land(World& w); void undo(const Json& before); Json state() const; void setState(const Json& j);   // launch cobra el cohete; follow mira los objetivos; land cierra el vuelo y recupera lo que quedo en la Tierra
    bool justDone = false; std::vector<double> tol;
private:
    bool ok_ = false, tried_ = false; void refill(); void finishJob(); void nextChapter(); SJob make(const SJob& t); std::unordered_map<std::string, const SUp*> by_; Json jobJson(const SJob& j) const;
};
std::string cash(double v);                                                                  // $ 1.250 / $ 3,4 M
std::string dayStr(double t, bool hour = false);                                             // "13 mar 2027"
std::unique_ptr<Scene> makeStory(); std::unique_ptr<Scene> makeCine(int which);              // which: 0 la noche del principio, 1 el final

} // namespace ig

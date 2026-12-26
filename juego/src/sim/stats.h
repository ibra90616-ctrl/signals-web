// Ignis — cuentas de diseno: etapas con delta-v y empuje/peso, centros de masa, presion y empuje, avisos del ingeniero.
#pragma once
#include "sim/vessel.h"

namespace ig {

struct BurnSeg { double dt = 0, F = 0, loss = 0, mdot = 0, m0 = 0, thrMin = 1; int stage = 0; double fix = 0; };       // F en vacio, loss: N por Pa de presion ambiente, fix: fraccion del empuje que no se regula (solidos)
struct StageStat { int stage = 0; double m0 = 0, m1 = 0, F = 0, loss = 0, dv = 0, dvSl = 0, tb = 0, dropped = 0; double isp() const { return m0 > m1 && dv > 0 ? dv / (9.80665 * std::log(m0 / m1)) : 0; } };
struct BurnPlan { std::vector<StageStat> st; std::vector<BurnSeg> seg; double dv() const { double s = 0; for (auto& a : st) s += a.dv; return s; } double time() const { double s = 0; for (auto& a : seg) s += a.dt; return s; } };
// Quema simulada de lo que queda, etapa por etapa. Si el vehiculo ya vuela, arranca con los motores encendidos.
BurnPlan burnPlan(const Vessel& v);
// Los mismos numeros, contados en la etapa que enciende los motores: soltar la cofia en medio no es otra etapa. 'tiene' dice si la etapa s enciende o separa algo.
inline bool motorType(PT t) { return t == PT::Engine || t == PT::SolidL || t == PT::SolidS || t == PT::Hybrid; }
std::vector<StageStat> byIgnition(const BurnPlan& p, const std::function<bool(int)>& tiene);

// Que pasa si se activa la etapa siguiente. drops: suelta algo; solo: nada mas que cofia o torre de escape; alive: lo que se suelta todavia empuja; spent: lo que se suelta ya gasto sus motores o tanques; ignites: enciende algun motor.
// media: lo que se suelta son motores prendidos que toman propelente de lo que queda arriba (etapa y media): conviene soltarlos cuando empujan de mas.
constexpr double G_MEDIA = 5.5;   // aceleracion (g) a la que se sueltan
struct NextStage { int stage = 0; bool drops = false, solo = false, alive = false, spent = false, ignites = false, media = false; double mass = 0, prop = 0, push = 0 /* N que todavia hace lo que se suelta */; bool due() const { return stage && drops && !alive && (solo || (spent && prop < .012 * mass)); } };
std::vector<char> seSuelta(const Vessel& v, int etapa);   // 1 en cada pieza que se va al activar esa etapa
NextStage nextStage(const Vessel& v);
std::array<std::string, 2> stageWords(const Vessel& v, int etapa);   // lo que hace esa etapa, en palabras: "Suelta los 2 boosters y enciende 1 motor" (cortes.cpp)

struct Note { int level = 0; std::string es, en; int uid = 0; };                                    // 0 dato, 1 aviso, 2 grave
struct CraftStats {
    double mass = 0, dry = 0, cost = 0, len = 0, width = 0; dvec3 com, comDry, cop, cot, cotDir; double cna = 0, stab = 0, stabDry = 0; int parts = 0, level = 0; double cdA = 0; BurnPlan plan; double waterAlt = 0; std::vector<Note> notes; bool control = false, engines = false; // stab: margen estatico en calibres
};
CraftStats craftStats(const Craft& c, BodyId b = EARTH, double alt = 0);
double dragArea(const Vessel& v, double mach, double alt = 5000);                                    // Cd*A de frente
int mainPart(const Vessel& v);                                                                       // pieza que se queda con el mando en cada separacion

} // namespace ig
